"""Measure and fault the imported worker loops using a real disposable accounting journal."""
import asyncio
from contextlib import ExitStack,closing
import hashlib,json,os,socket,sqlite3,sys,tempfile,time,zlib
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

HERE=Path(__file__).resolve().parent

def load(base):
    release=HERE/'private/release'
    sys.path.insert(0,str(base/'host'))
    import host_import_binding
    lock=host_import_binding.bootstrap()
    sys.path[:0]=[str(release),str(HERE),str(base/'amendment')]
    import observed_loop,cold_start,successor,telemetry,five_worker,receiver,test_veto
    assert cold_start._serve is observed_loop._serve
    for m in (observed_loop,cold_start,successor,telemetry):
        assert Path(m.__file__).parent==release
    host_import_binding.validate(lock)
    return (five_worker,observed_loop),telemetry,receiver,test_veto

def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()

def one(mod,tx,rx,fixture,fault,kind,*,history_full=False,sink_full=False):
    """Stop before slot fault. Measure complete tick bodies between scheduler yields."""
    clock=[59900];started=None;times=[];owners=[];ticks=[];timeline={};order=[]
    explicit=OSError('synthetic ownership failure')
    injected=None;pre=None
    now=time.perf_counter_ns
    with ExitStack() as stack:
        root=Path(stack.enter_context(tempfile.TemporaryDirectory(dir='/tmp',prefix='gate-lease-')))
        dest=str(root/'s')
        stack.enter_context(patch.object(tx,'DEST',dest));stack.enter_context(patch.object(rx,'DEST',dest))
        stack.enter_context(patch.dict(os.environ,{'INVOCATION_ID':'d'*32}))
        sock=stack.enter_context(socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM))
        sock.setsockopt(socket.SOL_SOCKET,socket.SO_PASSCRED,1);sock.bind(dest);sock.setblocking(False)
        if history_full:
            original_changes=tx.Changes
            class SaturatedHistory(original_changes):
                def __init__(self):
                    super().__init__()
                    for i in range(tx.MAX_CHANGES+1):
                        self.note(['parent_stop' if i%2 else 'resource_drain'],0,0,
                                  {'updated_monotonic':time.monotonic()},None)
            stack.enter_context(patch.object(tx,'Changes',SaturatedHistory))
        if sink_full:
            limit=int(Path('/proc/sys/net/unix/max_dgram_qlen').read_text())
            assert limit<=1024
            count=0
            for _ in range(10):
                fill=stack.enter_context(socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM|socket.SOCK_NONBLOCK))
                before=count
                while count<=limit+1:
                    try:fill.sendto(b'full',dest);count+=1
                    except BlockingIOError:break
                if before==count:break
            assert count==limit+1 and before==count
        w,_,__,model,accounts,_=stack.enter_context(fixture.accounting())
        proc=w.processor;j=proc.journal;dbpath=j.folder/'paper.sqlite3'
        # Commit a common flat starting checkpoint, then preserve ordinary commit cadence.
        j.flush_cohort(proc.engine.snapshot())
        async def pause(_):
            nonlocal started
            if started is not None:times.append(now()-started)
            await asyncio.sleep(0)
            clock[0]+=100
            started=now()
        async def feed(tape,connect,stop,active,stats,notify):await stop.wait()
        async def monitor(probe,risk,health,stop,folder,lifecycle):
            health.update(allow_new=True,draining=False,alerts=[],updated_monotonic=time.monotonic())
            await stop.wait()
        async def close(reader,stop,active):stop.set();await reader
        qt=dict(duplicates=0,rejected=0)
        def quote(t):
            return dict(mid='100',exchange_ms=t,receive_ms=t,id=t,bid='99',ask='101',bid_size='2',ask_size='3')
        def check():
            nonlocal pre
            owners.append(clock[0])
            if clock[0]!=fault:return True
            pre=(sum(bool(a.pending_side) for a in accounts.values()),sum(bool(a.position) for a in accounts.values()))
            timeline['fault']=now()
            if kind=='raised':raise explicit
            return False
        real_tick=proc.tick;real_abort=proc.abort
        def tick(t,*args,**kwargs):
            ticks.append(t)
            return real_tick(t,*args,**kwargs)
        def abort():
            timeline['abort']=now()
            real_abort()
            order.append('abort')
        real_deliver=tx.deliver
        def delivery(row):
            assert order and order[0]=='abort'
            order.append('packet')
            return real_deliver(row)
        stack.enter_context(patch.object(tx,'deliver',delivery))
        proc.tick=tick;proc.abort=abort
        changes=dict(ActiveProcessor=lambda *args:proc,asyncio=SimpleNamespace(Event=asyncio.Event,sleep=pause,create_task=asyncio.create_task),
            Tape=lambda:SimpleNamespace(at=quote,**qt),now_ms=lambda:clock[0]+2,collect=feed,operational_monitor=monitor,close_reader=close)
        for k,v in changes.items():stack.enter_context(patch.object(mod,k,v))
        try:
            asyncio.run(mod._serve(j,model,[],[],None,None,asyncio.Event(),0,
                    SimpleNamespace(ticks=123,assert_owner=check),root,'active'))
        except (RuntimeError,OSError) as exc:
            if kind=='raised':assert exc is explicit
            else:assert type(exc).__name__=='Hold' and str(exc)=='lost original writer lease'
            injected=type(exc).__name__
        assert injected and owners==list(range(60000,fault+100,100)) and ticks==owners[:-1]
        assert order[0]=='abort' and timeline['abort']>=timeline['fault']
        if fault in (60000,60100,60200):
            assert pre=={60000:(0,0),60100:(5,0),60200:(0,5)}[fault]
        with closing(sqlite3.connect(dbpath.as_uri()+'?mode=ro&immutable=1',uri=True)) as db:
            session=db.execute('select ended_ms,final_checkpoint,clean from sessions order by rowid desc limit 1').fetchone()
            assert session==(None,None,None)
            retained=db.execute("select v from meta where k='checkpoint'").fetchone()[0]
            cp=json.loads(zlib.decompress(retained))
            events=[(t,a,o,json.loads(zlib.decompress(blob))) for t,a,o,blob in db.execute('select * from events order by t,account,ordinal')]
            batches=[(t,json.loads(zlib.decompress(blob))) for t,blob in db.execute('select t,payload from decisions order by t')]
            last=db.execute('select max(t) from ticks').fetchone()[0]
            assert last==cp['timestamp_ms']<fault and all(t<fault for t,_,_,_ in events)
            result=digest(dict(durable=cp,events=events,batches=batches,session=session,engine=proc.engine.snapshot(),ticks=ticks))
        with rx.open_sink(root,readonly=False) as out:
            evidence=rx.Evidence(out)
            boot=Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')
            while True:
                try:assert rx.receive_one(sock,evidence,boot)==('rejected' if sink_full else 'recorded')
                except BlockingIOError:break
            records=sorted(evidence.uncontested().values(),key=lambda r:r['sequence'])
        expected='writer_lease_check_raised' if kind=='raised' else 'writer_lease_lost'
        if mod.__name__=='observed_loop' and not sink_full:
            assert [r['predicate'] for r in records[-2:]]==[[expected],['worker_exception']]
            assert len(records)==(tx.MAX_CHANGES+2 if history_full else 2)
            assert records[-1]['overflow']==int(history_full)
            assert all(r['checkpoint'] is None for r in records) and records[-1]['action']=='unclean'
        else:assert records==[]
        return dict(digest=result,check_count=len(owners),processed=len(ticks),pending=pre[0],exposed=pre[1],
                    durable=last,exception=injected,trace=[r['predicate'][0] for r in records],unclean=True,
                    abort_us=(timeline['abort']-timeline['fault'])/1000),times
