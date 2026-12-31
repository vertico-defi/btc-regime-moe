"""Injectable public snapshot transport for an independent, bounded recorder."""
import asyncio,json,time
from pathlib import Path
from book import Tape
from public_client import collect,close_reader
from arm import offer,MS

class SourceLog:
    """Bounded local evidence for independent chronological replay."""
    def __init__(self,stream,limit=96*1024**2):
        self.stream=stream
        self.limit=limit
        self.size=0
        self.count=0
        self.failed=False

    def append(self,kind,ts,quote=None):
        data=json.dumps([self.count,kind,ts,time.time_ns(),quote],separators=(',',':'),allow_nan=False).encode()+b'\n'
        try:
            if self.size+len(data)>self.limit:raise RuntimeError('source evidence capacity')
            if self.stream.write(data)!=len(data):raise OSError('incomplete source evidence')
        except Exception:
            self.failed=True
            raise
        self.size+=len(data)
        self.count+=1

class BoundedTape(Tape):
    def __init__(self,max_messages,source_log=None):
        super().__init__()
        self.limit=max_messages
        self.exhausted=False
        self.source_log=source_log

    def invalidate(self,t):
        super().invalidate(t)
        if self.source_log:self.source_log.append('invalidate',t)

    def accept(self,message,received_ms):
        if len(self.queue)>=self.limit:
            self.exhausted=True
            raise ValueError('shadow input queue exhausted')
        accepted=super().accept(message,received_ms)
        if accepted and self.source_log:
            self.source_log.append('book',received_ms,self.queue[-1][1])
        return accepted

async def record(connect,start,count,generation,fifo,stop,folder,max_messages=128,stop_on_overflow=False,ack=None):
    """Offer one genuinely observed frame per wake. All timestamps are actual wall time."""
    stopped=asyncio.Event()
    active={}
    stats=dict(accepted=0,reconnects=0)
    with (folder/'feed.jsonl').open('x') as feed,(folder/'offers.jsonl').open('x') as output,(folder/'input.jsonl').open('xb') as raw:
        source=SourceLog(raw)
        tape=BoundedTape(max_messages,source)
        def event(row):
            print(json.dumps(row,separators=(',',':')),file=feed)
        reader=asyncio.create_task(collect(tape,connect,stopped,active,stats,event))
        try:
            target=start
            end=start+100*count
            while target<end and not stop.is_set():
                await asyncio.sleep(max(0,(target*MS-time.time_ns())/1e9))
                if tape.exhausted or source.failed:raise RuntimeError('shadow input or evidence buffer exhausted')
                if reader.done():
                    reader.result()
                    raise RuntimeError('public reader exited')
                slot=time.time_ns()//(100*MS)*100
                if slot<target:raise RuntimeError('shadow capture clock regressed')
                if slot>=end:break
                quote=tape.at(slot)
                capture=time.time_ns()
                if slot*MS<=capture<(slot+100)*MS:
                    seq=(slot-start)//100
                    ok=offer(fifo,(generation,seq,slot,capture,quote))
                    receipt=[seq,capture,ok,quote is not None,source.count]
                    if ack is not None:receipt.extend((ack.value,time.time_ns()))
                    print(json.dumps(receipt),file=output)
                    if not ok and stop_on_overflow:raise RuntimeError('shadow capture FIFO overflow')
                target=slot+100
        finally:
            await close_reader(reader,stopped,active)
    return stats
