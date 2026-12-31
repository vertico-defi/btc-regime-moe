"""Bounded capture fan-out. Only the strict FIFO carries frames to the account writer."""
import asyncio,json,os,queue,socket,time
from contextlib import ExitStack
from common import paths,require,encoded,MIB,bind_parent
from compact import Archive,LIMITS
paths()
from shadow_adapter import BoundedTape
from public_client import collect,close_reader
NANO=10**6
def send(sock,kind,value):
    raw=encoded(value)+b'\n'
    packet=kind.encode()+b'\0'+raw
    require(len(packet)<=32768,'oversized evidence packet')
    if sock.send(packet,socket.MSG_DONTWAIT)!=len(packet):raise RuntimeError('short evidence enqueue')
def sink(sock,folder,owner):
    bind_parent(owner)
    streams={}
    with ExitStack() as stack:
        for name,limit in LIMITS.items():
            if name!='forecasts':streams[name]=Archive(stack.enter_context((folder/(name+'.elz')).open('xb',buffering=0)),limit)
        while True:
            packet=sock.recv(32769);require(packet and len(packet)<=32768,'lost archive transport')
            if packet==b'END':break
            tag,line=packet.split(b'\0',1);streams[tag.decode()].put(line)
        for stream in streams.values():stream.finish()
class Source:
    def __init__(self,archive,start):
        self.archive=archive;self.start=start;self.count=0;self.epoch=-1;self.bytes=0;self.failed=False
    def append(self,kind,ts,quote=None):
        try:self._append(kind,ts,quote)
        except Exception:
            self.failed=True
            raise
    def _append(self,kind,ts,quote):
        row=[self.count,kind,ts,time.time_ns(),quote]
        epoch=max(0,(ts-self.start)//7200000)
        require(epoch>=self.epoch,'source time regression across segment')
        if epoch!=self.epoch:self.bytes=0;self.epoch=epoch
        self.bytes+=len(encoded(row))+1
        require(self.bytes<=96*MIB,'two-hour source safety cap')
        send(self.archive,'input',row);self.count+=1
class FrameRouter:
    def __init__(self,fifo,score,archive,session,clock=time.time_ns):
        self.fifo,self.score,self.archive,self.clock=fifo,score,archive,clock
        self.session=session
    def offer(self,frame,seen,ack):
        generation,seq,t,cap,q=frame
        before_put=self.clock() if t%60000==0 else None
        try:self.fifo.put_nowait(frame);ok=True
        except queue.Full:ok=False
        seen_ack=ack.value;at=self.clock()
        send(self.archive,'offers',[seq,cap,ok,q is not None,seen,seen_ack,at])
        require(ok,'strict FIFO overflow')
        if t%60000==0:
            enqueued=self.clock()
            packet=encoded([self.session,t,cap,q,enqueued])
            try:sent=self.score.send(packet,socket.MSG_DONTWAIT)==len(packet)
            except BlockingIOError:sent=False
            send(self.archive,'routes',[generation,self.session,t,cap,before_put,at,enqueued,self.clock(),sent])
            # A full optional queue never blocks the strict writer. Record the missing comparison.
async def record(connect,meta,fifo,score,archive,ack,stop):
    start,count=meta['start'],meta['count']
    audit=Source(archive,start);tape=BoundedTape(128,audit)
    active={};done=asyncio.Event();stats=dict(accepted=0,reconnects=0)
    reader=asyncio.create_task(collect(tape,connect,done,active,stats,lambda r:send(archive,'feed',r)))
    router=FrameRouter(fifo,score,archive,meta['session']);target=start;end=start+count*100
    try:
        while target<end and not stop.is_set():
            await asyncio.sleep(max(0,(target*NANO-time.time_ns())/1e9))
            if reader.done():reader.result();raise RuntimeError('reader ended early')
            require(not tape.exhausted and not audit.failed,'input buffer or source evidence failed')
            slot=time.time_ns()//(100*NANO)*100
            require(slot==target,'capture slot lost or regressed')
            quote=tape.at(slot);cap=time.time_ns()
            require(slot*NANO<=cap<(slot+100)*NANO,'capture missed deadline')
            router.offer((meta['generation'],(slot-start)//100,slot,cap,quote),audit.count,ack)
            target+=100
        require(target==end,'interrupted capture')
    finally:await close_reader(reader,done,active)
    return stats
