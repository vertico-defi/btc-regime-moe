"""One disposable shadow interval. The public mode is reserved for a separately approved invocation."""
import asyncio,hashlib,json,multiprocessing as mp,os,queue,sys,time,uuid
from pathlib import Path
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out))
import qualification as q
arm=q.arm
from shadow_audit import audit

class LocalConnection:
    """Synthetic subscription with no socket or exchange access."""
    def __init__(self):self.i=0
    def __call__(self,url,**options):
        from public_client import URL
        assert url==URL
        return self
    async def __aenter__(self):return self
    async def __aexit__(self,*exc):return False
    async def send(self,data):
        from public_client import SUB
        assert all(json.loads(data)[k]==v for k,v in SUB.items())
    async def recv(self):
        await asyncio.sleep(.035)
        self.i+=1
        return json.dumps(arm.message(self.i,arm.wall()-5))

def producer(mode,meta,fifo,stop,folder,ack):
    from shadow_adapter import record
    from trusted_vendor import ensure
    ensure()
    from websockets.asyncio.client import connect as public_connect
    if mode=='fixture':connect=LocalConnection()
    elif mode=='public':
        def connect(url,**options):return public_connect(url,proxy=None,**options)
    else:raise ValueError('unknown transport')
    while arm.wall()<meta['start']-300 and not stop.is_set():stop.wait(.1)
    if stop.is_set():return
    try:
        stats=asyncio.run(record(connect,meta['start'],meta['count'],meta['generation'],fifo,stop,folder,stop_on_overflow=True,ack=ack))
        arm.dump(folder/'source-result.json',stats)
    except BaseException:
        stop.set()
        raise

def run(mode):
    # guarded.py is the sole entry point. Its independent watcher supervises this process group.
    assert os.environ.get('FIVE_SHADOW_GUARDED')=='1' and mode in ('fixture','public')
    from pathlib import Path
    from host_health import Health
    from verify import settings
    from five_pilot_plan import evaluate
    from live_risk import LiveRisk
    project=q.BASE.parents[1]
    models=arm.bind(project).load()
    settings()
    scope=out/'private'/('shadow-public' if mode=='public' else 'shadow-fixture-'+str(time.time_ns()))
    scope.mkdir(mode=0o700)
    assert scope.resolve()==scope
    minimum=max(evaluate()['required_free_bytes'],32914573422)+256*1024**2
    monitor=Health(project,minimum)
    current=monitor.read()
    assert not current['alerts']
    initial_missed=current['production_missed']
    risk=LiveRisk()
    start=((arm.wall()//60000+1)*60000 if mode=='public' else (arm.wall()//100+4)*100)
    if mode=='public' and start-arm.wall()<2000:start+=60000
    meta=dict(start=start,count=72000 if mode=='public' else 40,generation=uuid.uuid4().hex)
    arm.dump(scope/'run.json',meta)
    ctx=mp.get_context('fork');fifo=ctx.Queue(8);stop=ctx.Event()
    ack=ctx.Value('q',-1)
    p=ctx.Process(target=producer,args=(mode,meta,fifo,stop,scope,ack))
    root=scope/'fixture'
    # Fork the recorder before acquiring a SQLite connection or any journal leases.
    p.start()
    writer=None
    try:
        writer=arm.Writer(root,root/'tmp/synthetic/shadow',meta['generation'],start,models)
        poll=0
        expected_seq=0
        with (scope/'timings.jsonl').open('x') as timings:
            while True:
                if time.monotonic()>=poll:
                    current=monitor.read()
                    if current['production_missed']!=initial_missed:raise RuntimeError('production missed-slot counter changed during shadow observation')
                    if current['alerts']:raise RuntimeError('shadow host guard '+str(current['alerts']))
                    allowed=risk.update(time.monotonic(),{'alerts':[],'warnings':[]},tuple(current['swap']))['allow_new']
                    poll=time.monotonic()+2
                try:frame=fifo.get(timeout=.1)
                except queue.Empty:
                    if p.exitcode is not None:break
                    if arm.wall()>meta['start']+meta['count']*100+10000:raise RuntimeError('shadow producer did not close')
                    continue
                if stop.is_set() or frame[1]!=expected_seq:
                    raise RuntimeError('shadow recorder stopped or capture sequence incomplete')
                expected_seq+=1
                row=writer.accept(frame,allowed)
                if not isinstance(row,list):raise RuntimeError('unexpected duplicate')
                if writer.ack is not None:ack.value=(writer.ack-start)//100
                print(json.dumps(row,separators=(',',':')),file=timings)
        p.join(3)
        if p.exitcode!=0 or expected_seq!=meta['count']:raise RuntimeError('shadow recorder interrupted')
        writer.close(True)
        arm.dump(scope/'final-ack.json',dict(seq=(writer.j.last-start)//100,seen_ns=arm.ns()))
        writer=None
        summary=audit(scope,models,meta)
        assert not summary['overflow']
        arm.dump(scope/'verification.json',summary)
        print(json.dumps(summary))
    finally:
        stop.set()
        if writer:writer.close(False)
        p.join(3)
if __name__=='__main__':
    sys.path[:0]=[str(q.BASE.parents[1]/'experiments/gate_moe_forward_five/src'),str(q.BASE.parents[1]/'experiments/gate_moe_forward_expanded/src')]
    run(sys.argv[1])
