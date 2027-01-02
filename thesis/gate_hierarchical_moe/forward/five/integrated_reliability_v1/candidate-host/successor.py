"""Private parent-child handshake, ownership supervision and cold-start entry."""
import asyncio
import fcntl
from contextlib import contextmanager
import json
import os
from pathlib import Path
import select
import signal
import socket
import subprocess
import time
import uuid
import zlib

from contextlib import closing
from functools import partial
import sqlite3
import tempfile
import telemetry
from veto import Parent, ResourceDrain
from guarded_loop import _serve

from cutover import (AUTH, EVIDENCE, FOLDER, HERE, INTERIM, LEGACY, PILOT, PY, ROOT,
                     STATE, Grant, canonical, locked, require, sha)


def send(sock, doc):
    data=canonical(doc)
    require(len(data)<32768 and sock.send(data)==len(data),'incomplete private message')


def receive(sock):
    data,_,flags,_=sock.recvmsg(32768)
    require(data and not flags & socket.MSG_TRUNC,'lost supervisor or oversized message')
    return json.loads(data)


def committed_veto(path,session,slot):
    """Independently read the acknowledged session and durable accounting fence."""
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=.05)) as db:
        db.execute('pragma query_only=ON');db.execute('begin')
        row=db.execute('select id,ended_ms from sessions order by rowid desc limit 1').fetchone()
        if row!=(session,None):return False
        cp=json.loads(zlib.decompress(db.execute("select v from meta where k='checkpoint'").fetchone()[0]))
        expected={'VOL','NET','FIX','GATE','REG'}
        return (slot<=cp['timestamp_ms'] and not cp['faulted'] and not cp['pending_cohorts'] and
                set(cp['accounts'])=={json.dumps(['five',k],separators=(',',':')) for k in expected}
                and all(not a['pending_side'] for a in cp['accounts'].values())
                and db.execute('select 1 from ticks where t=?',(slot,)).fetchone()==(1,))

def supervise(host,log,recovery):
    import guard4b
    import service_identity
    from supervisor_lifecycle import ExternalRetirementEvidence,ParentGuard
    from final_checkpoint_identity import verified_interim
    from clock_guard import ClockProbe
    from five_worker import stable_binding
    host.grant.allow('open_recovery' if recovery else 'open_first')
    expected=log.get('final')
    receipt=Path(expected['receipt'])
    require(sha(receipt)==expected['digest'] and stable_binding(json.loads(receipt.read_bytes()))==
            expected['binding'],'final capture binding changed')
    args=host.worker_command()
    # Acquire the fence before fork. Its open description survives parent loss.
    with locked(STATE/'child.lock',True) as fence, _channels() as channels, tempfile.TemporaryFile(dir=STATE) as fence_stream:
        parent,child=channels
        gate=fence_stream.fileno()
        env={**os.environ,'FIVE_ADMISSION_FD':str(gate),'FIVE_CONTROL_FD':str(child.fileno()),'FIVE_FENCE_FD':str(fence.fileno())}
        proc=subprocess.Popen(args,stdin=subprocess.DEVNULL,env=env,cwd=ROOT,
                              pass_fds=(child.fileno(),fence.fileno(),gate))
        child.close()
        try:
            parent.settimeout(90)
            send(parent,dict(window=log.get('window')['window'],expected=expected,recovery=recovery))
            facts=receive(parent)
            pid=proc.pid
            identity=guard4b.identity(pid)
            require(identity and identity['parent']==os.getpid() and facts['pid']==pid and
                    facts['start_ticks']==identity['ticks'] and facts['binding']==expected['binding'] and
                    facts['cutoff']==expected['cutoff'] and facts['folder']==str(FOLDER),'child binding mismatch')
            receipt=Path(facts['receipt'])
            panel=Path(facts['panel'])
            require(receipt.parent==EVIDENCE and receipt.resolve()==receipt and panel.name=='panel.json' and
                    panel.parent.parent==FOLDER/'panels' and panel.resolve()==panel and
                    all(service_identity.owner_is_held(path,pid) for path in
                        (FOLDER.parent/'single_writer.lock',FOLDER/'writer.lock')) and
                    stable_binding(json.loads(receipt.read_bytes()))==expected['binding'],'unbound child journal')
            evidence=ExternalRetirementEvidence(host.units.names['paper'],LEGACY,('monitor.py','paper'),
                    LEGACY/'paper_state/writer.lock',pid,identity['ticks'],ROOT,args[1:],
                    LEGACY/'paper_state/paper.sqlite3',receipt,facts['digest'],verified_interim(EVIDENCE,INTERIM),
                    [LEGACY/n for n in ('statement.py','account.py','monitor.py')],require_disabled=True,
                    fragment=host.units.base/host.units.names['paper'])
            guard=ParentGuard(evidence,panel,pid,identity['ticks'],guard4b.identity)
            probe=ClockProbe(ROOT,ROOT.parent)
            host.grant.allow('bind_child')
            log.put('child:'+uuid.uuid4().hex,facts)
            send(parent,{'ack':facts['digest']})
            def session():
                with closing(sqlite3.connect((FOLDER/'paper.sqlite3').as_uri()+'?mode=ro', uri=True,
                                             timeout=.1)) as db:
                    row = db.execute('select id,ended_ms from sessions order by rowid desc limit 1').fetchone()
                require(row and row[1] is None, 'no open worker session')
                return row[0]
            admission = Parent(parent,pid,identity['ticks'],session,gate,
                               lambda sid,slot:committed_veto(FOLDER/'paper.sqlite3',sid,slot))
            previous=previous_stamp=None;seq=0;diagnostic=None
            while proc.poll() is None:
                sample,fatal=guard.observe(probe.read())
                stamp=telemetry.stamp();seq+=1
                try:
                    admission.observe(sample,fatal,time.monotonic(),guard.seen)
                    if admission.receipt is not None:
                        log.put('admission:'+str(pid)+':'+str(identity['ticks'])+':'+str(admission.seq),admission.receipt)
                        admission.recorded()
                except ResourceDrain as exc:
                    first_failure=(stamp,str(exc))
                    diagnostic=(previous,previous_stamp,sample,stamp,seq,fatal)
                    raise RuntimeError('supervisor requested a guarded drain: '+str(sample['alerts']))
                except (RuntimeError, ValueError, OSError, TypeError, KeyError) as exc:
                    first_failure=(stamp,str(exc))
                    raise RuntimeError('admission or lifecycle evidence unavailable: '+str(exc)) from exc
                previous,previous_stamp=sample,stamp
                host.frozen()
                host.grant.allow('supervise')
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    continue
            require(proc.wait()==0,'successor exited with a failure')
            return 'successor_cleanly_drained'
        finally:
            parent.close()
            if "first_failure" in locals():
                telemetry.report("parent",pid,identity["ticks"],None,2000000000,first_failure[0],"admission",
                    ["resource_policy" if diagnostic is not None else "other_validation"],"entries_prohibited",
                    details={"predicate":first_failure[1]})
            try:proc.wait(timeout=680)
            finally:
                if locals().get("diagnostic") is not None:telemetry.parent(diagnostic,pid,identity["ticks"])
                if "first_failure" in locals():
                    print(json.dumps(dict(status="first_parent_guard_failure",stamp=first_failure[0],
                                 predicate=first_failure[1],worker_pid=pid,start_ticks=identity["ticks"])),flush=True)


@contextmanager
def _channels():
    parent,child=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
    with parent,child:
        yield parent,child


class ChildAuthority:
    def __init__(self,grant,sock,expected):
        self.grant=grant
        self.sock=sock
        self.expected=expected
        self.bound=False

    def require_action(self,action):
        if action in ('arm','recover','begin_session'):
            require(self.bound and not select.select([self.sock],[],[],0)[0],'parent unavailable')
        return self.grant.allow(action)

    def bind_child(self,**facts):
        self.grant.allow('bind_child')
        require(facts['binding']==self.expected['binding'] and facts['cutoff']==self.expected['cutoff'],
                'child independently rejected stopped evidence')
        send(self.sock,{k:str(v) if isinstance(v,Path) else v for k,v in facts.items()})
        self.bound=receive(self.sock)=={'ack':facts['digest']}
        return self.bound


def worker(grant,ready,connector=None):
    import cold_start
    import five_models
    import trusted_vendor
    from host_dispatch_binding import decode_window
    from five_pilot_plan import evaluate
    from standby_entry import StrictProbe
    import host_import_binding
    trusted_vendor.ensure()
    from websockets.asyncio.client import connect
    host_import_binding.validate(ready.lock)
    with os.fdopen(int(os.environ.pop('FIVE_FENCE_FD')),'rb') as fence, socket.socket(
            fileno=int(os.environ.pop('FIVE_CONTROL_FD'))) as channel:
        require(os.path.samestat(os.fstat(fence.fileno()),(STATE/'child.lock').stat(follow_symlinks=False)),
                'wrong inherited launch fence')
        fcntl.flock(fence,fcntl.LOCK_EX|fcntl.LOCK_NB)
        gate=int(os.environ.pop('FIVE_ADMISSION_FD'))
        channel.settimeout(90)
        msg=receive(channel)
        startup=json.loads((FOLDER/'standby_plan.json').read_bytes())
        current=evaluate()
        required=sum(current[k] for k in ('drain_bytes','synthetic_own_operating_allowance_bytes',
                     'unexplained_24h_allowance_bytes','legacy_24h_allowance_bytes'))
        require(current['status']=='pilot_preflight_pass_pending_independent_review' and
                startup['drain_bytes']>=required and sha(PILOT/'PILOT_RECOVERY_INDEPENDENT.json')==
                startup['pilot_receipt_sha256'],'source or capacity check failed')
        signature=dict(schema='five_production_v1',roster=list(five_models.ROSTER),
                       plan_sha256=sha(FOLDER/'standby_plan.json'))
        plan=dict(cohort_id='five',roster=list(five_models.ROSTER),initial_wealth=10000,
                  recipe_sha256=startup['source_sha256']['five_models.py'],
                  verification_sha256=grant.plan['sources'][str(PILOT/'plan.json')])
        models=five_models.load()
        mean,std=models.reference.head[42][:2]
        async def run():
            stop=asyncio.Event()
            loop=asyncio.get_running_loop()
            for sig in (signal.SIGINT,signal.SIGTERM):loop.add_signal_handler(sig,stop.set)
            host=ChildAuthority(grant,channel,msg['expected'])
            # A socket becomes readable on parent death. Register after the synchronous
            # handshake, which has to consume its acknowledgement first.
            # The worker consumes authenticated commands and EOF at its tick boundary.
            return await cold_start.run_successor(folder=FOLDER,signature=signature,plan=plan,
                    models=models,mean=mean,std=std,probe=StrictProbe(ROOT,ROOT.parent),connect=connector or connect,
                    stop=stop,drain_bytes=startup['drain_bytes'],window=decode_window(msg['window']),
                    interim_dir=INTERIM,prior_binding=msg['expected']['binding'] if msg['recovery'] else None,
                    host=host,serve=partial(_serve,channel=channel,gate=gate))
        print(json.dumps(asyncio.run(run())),flush=True)
