"""Exercise the proposed public parser/reconnect path through actual IPC and journal commits, without network."""
import asyncio,json,multiprocessing as mp,queue,sys,time
from pathlib import Path
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out))
import qualification as q
arm=q.arm
def producer(start,fifo,stop,folder):
    from public_client import SUB,URL
    from shadow_adapter import record
    class Stream:
        def __init__(self):self.i=0;self.connections=0
        def __call__(self,url,**options):
            assert url==URL and options['max_queue']==128
            self.connections+=1
            return self
        async def __aenter__(self):return self
        async def __aexit__(self,*exc):return False
        async def send(self,data):
            req=json.loads(data)
            assert all(req[k]==v for k,v in SUB.items())
        async def recv(self):
            if self.connections==1 and self.i==5:
                self.i+=1
                return '{'
            await asyncio.sleep(.035)
            self.i+=1
            return json.dumps(arm.message(self.i,arm.wall()-2))
    transport=Stream()
    stats=asyncio.run(record(transport,start,30,'transport',fifo,stop,folder))
    assert transport.connections==2 and stats['reconnects']==1 and stats['accepted']>10
    arm.dump(folder/'stats.json',stats)

def main():
    models=arm.bind(q.BASE.parents[1]).load()
    from shadow_adapter import BoundedTape,SourceLog
    from reconcile import db_read
    tape=BoundedTape(2)
    for i in range(2):tape.accept(arm.message(i,1000+i),1000+i)
    try:tape.accept(arm.message(2,1002),1002)
    except ValueError:pass
    assert tape.exhausted and len(tape.queue)==2
    import io
    cap=SourceLog(io.BytesIO(),1)
    try:cap.append('invalidate',1000)
    except RuntimeError:pass
    assert cap.failed and cap.count==0
    folder=out/'private/transport-audited';folder.mkdir()
    root=folder/'fixture'
    start=(arm.wall()//100+2)*100
    w=arm.Writer(root,root/'tmp/synthetic/transport','transport',start,models)
    ctx=mp.get_context('fork');fifo=ctx.Queue(8);stop=ctx.Event()
    p=ctx.Process(target=producer,args=(start,fifo,stop,folder))
    p.start();frames=[]
    try:
        while True:
            try:frame=fifo.get(timeout=.1)
            except queue.Empty:
                if p.exitcode is not None:break
                continue
            w.accept(frame,True);frames.append(frame)
            if frame[1]==16:time.sleep(.245)
        p.join(2)
        assert p.exitcode==0
        w.close(True)
    finally:
        stop.set();p.join(2)
    offers=[json.loads(l) for l in (folder/'offers.jsonl').read_text().splitlines()]
    assert len(offers)==30 and [f[1] for f in frames]==[r[0] for r in offers if r[2]]==list(range(30))
    empty=[f[1] for f in frames if f[4] is None]
    assert empty and any(f[4] is not None and f[1]>max(empty) for f in frames)
    for _,_,t,cap,book in frames:
        assert t<=cap//arm.MS<t+100 and (not book or book['exchange_ms']<=book['receive_ms']<=t and t-book['exchange_ms']<=2000)
    inputs=[json.loads(line) for line in (folder/'input.jsonl').read_text().splitlines()]
    # Independently consume the normalized messages visible at each actual offer.
    # An invalidation clears all prior quotes; only a genuinely received fresh book can replace it.
    from collections import deque
    pending=deque()
    last=None
    cursor=0
    for offer,frame in zip(offers,frames,strict=True):
        _,_,_,_,seen=offer
        assert cursor<=seen<=len(inputs)
        for seq,kind,received,observed,book in inputs[cursor:seen]:
            assert seq==cursor and observed<=frame[3]
            cursor+=1
            if kind=='invalidate':
                pending.clear()
                last=None
            else:
                assert kind=='book' and received==book['receive_ms']
                pending.append(book)
        while pending and pending[0]['receive_ms']<=frame[2]:last=pending.popleft()
        eligible=last if last and frame[2]-last['exchange_ms']<=2000 else None
        assert frame[4]==eligible
    with db_read(w.j.folder/'paper.sqlite3') as db:
        assert db.execute('pragma integrity_check').fetchone()==('ok',)
        assert db.execute('select count(*) from ticks where bid is null').fetchone()==(len(empty),)
    arm.dump(out/'transport.json',dict(scheduled=30,committed=len(frames),invalid_slots=len(empty),reconnects=1,ingress_bound_test=True,normalized_source_replay=len(frames),source_audit_capacity_fail_closed=True,ipc_capacity=8,transport='injected synthetic websocket interface; zero network connections'))
if __name__=='__main__':main()
