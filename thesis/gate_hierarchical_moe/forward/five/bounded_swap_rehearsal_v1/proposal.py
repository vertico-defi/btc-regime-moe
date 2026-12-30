"""Read-only production preflight and host-sealed proposal. No service mutations."""
from contextlib import closing
import datetime as dt
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
import uuid
import zlib

HERE=Path(__file__).resolve().parent
BASE=HERE.parent
sys.path[:0]=[str(HERE),str(BASE/'host'),str(BASE/'recovery')]
import cutover as c
from release_pair import FILES, fingerprint, prepare as prepare_release
import recover
from lifecycle_readiness import Readiness

PURPOSE='gate-five-bounded-swap-proposal'


def production():
    ready=Readiness()
    import guard4b
    import service_identity as si
    import successor_heartbeat
    from five_pilot_plan import evaluate
    from account import Account
    from production_views import open_database
    grant=c.Grant(c.AUTH)
    grant.allow('open_recovery')
    state=c.show(c.UNIT)
    c.require(state['ActiveState']=='active' and state['SubState']=='running' and not state['Job'] and
              state['NeedDaemonReload']=='no' and not state['DropInPaths'] and state['SendSIGKILL']=='no' and
              state['TimeoutStopUSec']=='infinity' and state['Restart']=='on-failure' and
              c.sha(Path(state['FragmentPath']))==grant.plan['supervisor_sha256'],'service authority differs')
    parent=int(state['MainPID'])
    with closing(sqlite3.connect((c.STATE/'transition.sqlite3').as_uri()+'?mode=ro',uri=True)) as ledger:
        ledger.execute('begin')
        c.require(ledger.execute('pragma quick_check').fetchall()==[('ok',)],'controller journal integrity')
        records={k:json.loads(v) for k,v in ledger.execute('select label,data from log order by seq')}
    c.require(records['plan']==grant.fingerprint and records['launch'] and 'rolled_back' not in records,
              'transition evidence changed')
    host=c.Production(ready,grant)
    host.units=c.Units(c.NAMES,grant.plan['units'],grant.allow)
    host.public_final=records['public_final']
    host.frozen()
    host.units.inactive('paper')
    child=[v for k,v in records.items() if k.startswith('child:')][-1]
    pid=child['pid']
    ident=guard4b.identity(pid)
    c.require(ident and ident['parent']==parent and ident['ticks']==child['start_ticks'] and
              si.matching_writers(c.ROOT,host.worker_command()[1:])==[pid] and
              all(si.owner_is_held(path,pid) for path in (c.FOLDER/'writer.lock',
                 c.FOLDER.parent/'single_writer.lock',c.LEGACY/'paper_state/writer.lock')) and
              c.sha(Path(child['receipt']))==child['digest'] and c.sha(Path(records['final']['receipt']))==
              records['final']['digest'] and child['binding']==records['final']['binding'],'exclusive writer or retirement evidence')
    budget=evaluate()
    c.require(budget['status']=='pilot_preflight_pass_pending_independent_review' and
              budget['free_bytes']>=budget['required_free_bytes'],'disk or scientific prerequisite failed')
    frames=[]
    for i in range(2):
        sample=ready.probe.read()
        c.require(not sample['warnings'] and sample['service_state']=='inactive' and sample['monitor_count']==0 and
                  set(sample['alerts'])<={'paper_process_unconfirmed','missing_or_stale_panel_stat'} and
                  sample['mem_available_kib']>=4*1024**2,'host prerequisites or resource headroom')
        c.require(successor_heartbeat.check(Path(child['panel']),pid,ident['ticks'],guard4b.identity),'worker heartbeat')
        c.require(all((c.FOLDER/n).is_file() and (c.FOLDER/n).resolve()==c.FOLDER/n
                      for n in ('paper.sqlite3-wal','paper.sqlite3-shm')), 'active journal sidecars unavailable')
        with closing(open_database(c.FOLDER)) as db:
            db.execute('begin')
            if not i:c.require(db.execute('pragma quick_check').fetchall()==[('ok',)],'journal integrity')
            cp=json.loads(zlib.decompress(db.execute("select v from meta where k='checkpoint'").fetchone()[0]))
            recover.validate_cohort(db,cp)
            balances={json.loads(k)[1]:Account.from_dict(a).cash for k,a in cp["accounts"].items()}
            slot,exchange,receive=db.execute('select t,exchange_ms,receive_ms from ticks order by t desc limit 1').fetchone()
            sid,last=db.execute('select id,ended_ms from sessions order by rowid desc limit 1').fetchone()
            at=time.time_ns()//1000000
            c.require(last is None and not cp['faulted'] and slot==cp['timestamp_ms'] and
                      exchange<=receive<=slot<=at and at-exchange<=2000,'stale journal or invalid quote')
            batch=[]
            for t,raw in db.execute('select t,payload from decisions order by t desc limit 3'):
                a=json.loads(zlib.decompress(raw))
                c.require(set(a['predictions'])=={'VOL','NET','FIX','GATE','REG'},'incomplete decision')
                batch.append([t,a['finished_ms']-t,a['risk_allowed']])
            frames.append(dict(slot=slot,exchange=exchange,age_ms=at-exchange,session=sid,decision=batch,
                               t0=cp['cohort_index']['five']['t0'],accounts=len(cp['accounts']),cash=balances))
        if not i:time.sleep(2.1)
    c.require(frames[1]['session']==frames[0]['session'] and frames[1]['slot']>frames[0]['slot'] and
              c.show(c.UNIT)['InvocationID']==state['InvocationID'],'worker changed across observations')
    timer=c.show('gate-five-recovery.timer')
    c.require(timer['ActiveState']=='active' and timer['UnitFileState']=='enabled','recovery timer unavailable')
    return grant,dict(invocation=state['InvocationID'],parent=parent,worker=pid,start_ticks=ident['ticks'],
                      journal_generation=c.FOLDER.name,frames=frames,required_bytes=budget['required_free_bytes'],
                      free_bytes=budget['free_bytes'],available_kib=sample['mem_available_kib'],
                      memory_psi=sample['memory_psi'],io_psi=sample['io_psi'],swap_pages=sample['swap_pages'],
                      parameter_count=len(grant.plan['frozen_parameters']),parameter_manifest=c.digest(grant.plan['frozen_parameters']),
                      source_count=len(grant.plan['sources']),predecessor_source_manifest=c.digest(grant.plan['sources']),
                      retirement_binding=records['final']['binding'])


def seal(doc,folder):
    raw=c.canonical(doc)
    credential=folder/'proposal.cred'
    name='--name='+PURPOSE
    encoded=subprocess.run(['/usr/bin/systemd-creds','--user','--with-key=host',name,
        '--not-after=@'+str(doc['rollback_until']),'encrypt','-','-'],input=raw,check=True,capture_output=True).stdout
    c.create(folder/'proposal.json',raw)
    c.create(credential,encoded)
    verified=subprocess.run(['/usr/bin/systemd-creds','--user',name,'decrypt',str(credential),'-'],
                            check=True,capture_output=True).stdout
    c.require(verified==raw and c.digest(doc)==c.sha(folder/'proposal.json'),'proposal readback')
    wrong=subprocess.run(['/usr/bin/systemd-creds','--user','--name=gate-five-bounded-swap-active',
                          'decrypt',str(credential),'-'],capture_output=True)
    c.require(wrong.returncode!=0,'proposal accepted in active credential namespace')


def main():
    os.umask(0o077)
    c.require(sys.flags.isolated and sys.flags.dont_write_bytecode and Path(sys.executable)==c.PY,
              'use verified interpreter with -I -B')
    grant,host=production()
    if sys.argv[1:]==['check']:
        print(json.dumps(host,indent=2))
        return
    c.require(sys.argv[1:]==['prepare'],'choose check or prepare')
    result=json.loads((HERE/'qualified.json').read_bytes())
    files={n:c.sha(HERE/'staged'/n) for n in FILES}
    c.require(result['status']=='verified' and result['files']==files,'release has no matching rehearsal evidence')
    now=int(time.time())
    doc=dict(purpose='proposal-only',uid=os.getuid(),attempt=uuid.uuid4().hex,
             predecessor=grant.fingerprint,issued=now,switch_until=now+4*3600,rollback_until=now+8*3600,
             operate_until=grant.plan['operate_until'],unit=c.UNIT,files=files,host=host,
             previous_tree=fingerprint(BASE/'host'),rehearsal=c.sha(HERE/'qualified.json'),
             release_pair_tool=c.sha(HERE/'release_pair.py'),
             limits=dict(max_swap_in_bytes=32768,swap_out_bytes=0,min_available_kib=4194304,
                         memory_psi=[5,1],io_psi=[20,5],minimum_quiet_samples=3,
                         quiet_span_from_first_healthy_seconds=6,repeat_window_seconds=10,
                         max_sample_gap_seconds=4,ack_ms=450),
             actions=['Revalidate both source bindings, journal generation, enrollment, ownership, flat account boundary and resources.',
                      'Gracefully stop only the enrolled five-portfolio unit. Confirm empty worker leases and a clean, matching durable checkpoint.',
                      'Seal a recovery-only addendum bound to this proposal and predecessor; exchange the complete host release directories while fenced.',
                      'Request one normal start of the same unit and journal. Preserve the existing user-manager and timer retry limits.',
                      'Verify quote progression, five accounts, three consecutive simultaneous decisions and inference timing after the causal warm-up.',
                      'On verification failure, gracefully stop the candidate, reconcile the unchanged enrolled journal and restore the preserved predecessor release.',
                      'Resume only the five-portfolio unit under its original grant. Preserve candidate evidence and any legitimate intervening marks or fills.'],
             exclusions=['scientific parameters','new enrollment','retired services','live orders','warm-up or scheduling changes',
                         'service and timer definitions','raw market data export','unrelated workloads'])
    folder=HERE/'proposals'/doc['attempt']
    folder.mkdir(mode=0o700,parents=True)
    before,after=prepare_release(BASE/'host',HERE/'staged',folder/'candidate-host')
    c.require(before==doc['previous_tree']==result['service_switch']['previous'] and
              after==result['service_switch']['candidate'],'prepared trees differ from same-unit rehearsal')
    doc['candidate_tree']=after
    seal(doc,folder)
    print(json.dumps(dict(path=str(folder),sha256=c.digest(doc),
                 switch_until=dt.datetime.fromtimestamp(doc['switch_until'],dt.timezone.utc).isoformat(),
                 rollback_until=dt.datetime.fromtimestamp(doc['rollback_until'],dt.timezone.utc).isoformat(),host=host),indent=2))

if __name__=='__main__':main()
