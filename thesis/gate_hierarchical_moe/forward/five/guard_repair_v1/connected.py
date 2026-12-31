"""Run the original and copied producer, pair with the original reader, without service dispatch."""
from contextlib import ExitStack
import importlib.util
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch

HERE=Path(__file__).resolve().parent

def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj)
    return obj

def pair(base,release,mode,destination,flags):
    import telemetry,receiver
    sys.path.insert(0,str(base/'host'))
    with tempfile.TemporaryDirectory() as td,ExitStack() as stack:
        root=Path(td);sock=stack.enter_context(socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM))
        # Short scoped socket name fits sun_path on this host.
        syspath=Path(tempfile.mkdtemp(dir='/tmp',prefix='gate-diag-'))
        stack.callback(syspath.rmdir)
        root=syspath
        owner=stack.enter_context(tempfile.TemporaryDirectory(dir=root))
        root=Path(owner)
        dest=str(root/'sink');stack.enter_context(patch.object(telemetry,'DEST',dest))
        stack.enter_context(patch.object(receiver,'DEST',dest))
        sock.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1)
        stack.enter_context(patch.dict(os.environ,{'INVOCATION_ID':'d'*32}))
        if destination=='unavailable':pass
        elif destination=='failed':(root/'sink').touch()
        else:
            sock.bind(dest);sock.setblocking(False)
            if destination=='full':
                # EAGAIN from a single sender may be its own send-buffer limit.
                limit=int(Path('/proc/sys/net/unix/max_dgram_qlen').read_text())
                assert limit<=1024, 'fixture memory budget'
                count=0
                for _ in range(10):
                    fill=stack.enter_context(socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM|socket.SOCK_NONBLOCK))
                    before=count
                    while count<=limit+1:
                        try:fill.sendto(b'full',dest);count+=1
                        except BlockingIOError:break
                    if before==count:break
                assert count==limit+1 and before==count, 'receiver capacity unverified'
        supervisor=module('isolated_parent',(release if mode=='instrumented' else base/'host')/'successor.py')
        (root/'receipt').write_text('{}')
        expected=dict(receipt=str(root/'receipt'),digest=supervisor.sha(root/'receipt'),binding='fixture',cutoff=100)
        log=SimpleNamespace(get={'window':{'window':'fixture'},'final':expected}.get,put=lambda *a:None)
        clean=dict(alerts=[],warnings=[],swap_pages=[200,2],free_bytes=40*1024**3,memory_psi=[0,0],io_psi=[0,0],mem_available_kib=6*1024**2)
        samples=iter([clean,dict(clean,alerts=flags,swap_pages=[202,2])])
        def identity(pid):
            fields=Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()
            return dict(parent=int(fields[1]),ticks=int(fields[19]))
        detected=[]
        def read():
            sample=next(samples)
            if sample['alerts']:
                assert (root/'exposed').exists()
                detected.append(time.monotonic_ns())
            return sample
        sources=dict(guard4b=SimpleNamespace(identity=identity),service_identity=SimpleNamespace(owner_is_held=lambda *a:True),
                     supervisor_lifecycle=SimpleNamespace(ExternalRetirementEvidence=lambda *a,**kw:None,ParentGuard=lambda *a:SimpleNamespace(observe=lambda s:(s,[]))),
                     final_checkpoint_identity=SimpleNamespace(verified_interim=lambda *a:None),clock_guard=SimpleNamespace(ClockProbe=lambda *a:SimpleNamespace(read=read)),
                     five_worker=SimpleNamespace(stable_binding=lambda _: 'fixture'))
        stack.enter_context(patch.dict(sys.modules,sources))
        for key in ('ROOT','STATE','FOLDER','EVIDENCE','LEGACY','INTERIM'):stack.enter_context(patch.object(supervisor,key,root))
        host=SimpleNamespace(grant=SimpleNamespace(allow=lambda _:None),units=SimpleNamespace(names={'paper':'fixture'},base=root),
            worker_command=lambda:[sys.executable,'-IB',str(HERE/'fixture_child.py'),str(base),str(root),str(release),mode],frozen=lambda:None)
        try:supervisor.supervise(host,log,True)
        except RuntimeError as err:assert str(err)=='supervisor requested a guarded drain: '+repr(flags)
        else:raise AssertionError('missing original guard exception')
        facts=json.loads((root/'committed.json').read_text())
        assert facts['entries']==facts['exits']==5
        with receiver.open_sink(root,readonly=False) as out:
            evidence=receiver.Evidence(out)
            if destination in ('healthy','blocked','full'):
                boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
                while True:
                    try:result=receiver.receive_one(sock,evidence,boot)
                    except BlockingIOError:break
                    assert result=='recorded' or destination=='full' and result=='rejected'
            assert not evidence.conflict_keys()
            rec=list(evidence.uncontested().values())
        if mode=='instrumented' and destination in ('healthy','blocked'):
            assert {r['actor'] for r in rec}=={'worker','parent'}
            assert all((r['pid'],r['start_ticks'])==(facts['pid'],facts['ticks']) for r in rec)
            assert all(r['session']==facts['session'] for r in rec if r['actor']=='worker')
            assert any(r['checkpoint']==facts['checkpoint'] for r in rec)
            assert any(r['predicate']==flags and r['delta_bytes']==[8192,0] for r in rec)
        else:assert not rec
        # Same legacy inputs irrespective of diagnostic loss. No supplemental packets enter the journal reader.
        sys.path.insert(0,str(base/'recovery'));from test_recover import incident,INV
        import recover
        rows=incident(flags);msg=json.loads(rows[0]['MESSAGE']);msg['last_timestamp_ms']=facts['checkpoint']
        rows[0]['MESSAGE']=json.dumps(msg)
        with patch.object(recover.c,'ctl',side_effect=AssertionError('dispatch forbidden')):
            outcome=recover.assess_incident(rows,INV,3600000003)
        assert outcome.checkpoint==facts['checkpoint']
        eof,drain=facts['safety']['eof'],facts['safety']['drain']
        assert detected[0]<=eof<=drain
        return facts['digest'],dict(trigger_to_eof_us=(eof-detected[0])/1000,trigger_to_begin_drain_us=(drain-detected[0])/1000,receipts=len(rec),entries=facts['entries'],exits=facts['exits'],recovery=outcome.reason,
              checkpoint=facts['checkpoint'],predicates=[r['predicate'] for r in rec])
