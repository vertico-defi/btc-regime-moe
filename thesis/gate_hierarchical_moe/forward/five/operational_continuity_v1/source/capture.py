"""One bounded public BTC_USDT L1 recorder. Independent of portfolio accounting."""
import asyncio,fcntl,hashlib,json,os,queue,shutil,signal,sqlite3,sys,threading,time,uuid
from pathlib import Path
HOME=Path(__file__).resolve().parent
PROJECT=HOME.parents[2]
FIVE=PROJECT/'experiments/gate_moe_forward_five'
EXPANDED=FIVE.parent/'gate_moe_forward_expanded/src'
sys.path[:0]=[str(HOME),str(EXPANDED),str(FIVE/'src')]
from public_client import collect,close_reader,now_ms
from bounded_tape import BoundedTape
CAP=2*1024**3
RESERVE=33854097518
STATE=HOME/'state'
DB=STATE/'capture.sqlite3'
VER='five-public-capture/1'
def require(ok,reason):
    if not ok:raise RuntimeError(reason)
class StreamTape(BoundedTape):
    def __init__(self):
        super().__init__(128);self.connection=0
    def invalidate(self,t):
        self.connection+=1
        super().invalidate(t)
def resources(folder,limit):
    mem=int(next(s.split()[1] for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:')))
    if mem<4*1024**2 or shutil.disk_usage(folder).free<RESERVE+32*1024**2:return False
    if sum(p.stat().st_size for p in folder.glob('capture.sqlite3*'))>limit-8*1024**2:return False
    for name,bounds in [('memory',(5,1)),('io',(20,5))]:
        rows=Path('/proc/pressure',name).read_text().splitlines()
        for row,maximum in zip(rows,bounds):
            if float(row.split()[1].split('=')[1])>=maximum:return False
    return True
class Sink(threading.Thread):
    def __init__(self,path,limit=CAP):
        super().__init__(name='capture-persistence');self.path=path;self.limit=limit
        self.frames=queue.Queue(128);self.error=None;self.closing=threading.Event()
    def run(self):
        try:
            db=sqlite3.connect(self.path,timeout=1,isolation_level=None)
            try:
                require(db.execute('pragma journal_mode=WAL').fetchone()==('wal',),'WAL unavailable')
                db.execute('pragma synchronous=FULL')
                db.execute('pragma wal_autocheckpoint=256')
                db.execute('pragma max_page_count='+str(self.limit//4096))
                db.execute('create table if not exists frame(t integer primary key, capture_ns integer not null, stream text not null, epoch integer not null, quote blob, accepted integer not null, reconnects integer not null)')
                last=db.execute('select max(t) from frame').fetchone()[0] or 0
                while not self.closing.is_set() or not self.frames.empty():
                    try:row=self.frames.get(timeout=.1)
                    except queue.Empty:continue
                    require(row[0]>last,'regressing durable capture');last=row[0]
                    db.execute('insert into frame values(?,?,?,?,?,?,?)',row)
            finally:db.close()
        except BaseException as exc:self.error=exc
async def record(connect,path=DB,stop=None,limit=CAP,guard=resources):
    stop=asyncio.Event() if stop is None else stop
    sink=Sink(path,limit);tape=StreamTape();stats=dict(accepted=0,reconnects=0);active={}
    stream=uuid.uuid4().hex;reader_stop=asyncio.Event()
    require(guard(path.parent,limit),'capture headroom')
    sink.start()
    reader=asyncio.create_task(collect(tape,connect,reader_stop,active,stats))
    target=(now_ms()//100+1)*100;next_guard=0
    try:
        while not stop.is_set():
            await asyncio.sleep(max(0,(target*1000000-time.time_ns())/1e9))
            if sink.error:raise sink.error
            if reader.done():reader.result();raise RuntimeError('public reader stopped')
            require(not tape.exhausted,'bounded input overflow')
            if time.monotonic()>=next_guard:
                require(guard(path.parent,limit),'capture health or storage limit')
                next_guard=time.monotonic()+1
            slot=now_ms()//100*100
            require(slot>=target-100,'capture clock regression')
            if slot<target:continue
            q=tape.at(slot);cap=time.time_ns()
            if slot*1000000<=cap<(slot+100)*1000000:
                buf=json.dumps(q,separators=(',',':'),allow_nan=False).encode() if q is not None else None
                sink.frames.put_nowait((slot,cap,stream,tape.connection,buf,stats['accepted'],stats['reconnects']))
            target=slot+100
    finally:
        try:await close_reader(reader,reader_stop,active)
        finally:
            sink.closing.set()
            while sink.is_alive():await asyncio.sleep(.01)
            sink.join()
            if sink.error:raise sink.error
async def main():
    from trusted_vendor import ensure
    ensure()
    from websockets.asyncio.client import connect
    stop=asyncio.Event();loop=asyncio.get_running_loop()
    for sig in (signal.SIGTERM,signal.SIGINT):loop.add_signal_handler(sig,stop.set)
    await record(lambda url,**opts:connect(url,proxy=None,**opts),stop=stop)
if __name__=='__main__':
    os.umask(0o077)
    expected=json.loads((HOME/'capture-sources.json').read_text())
    for name,h in expected.items():require(hashlib.sha256(Path(name).read_bytes()).hexdigest()==h,'recorder binding '+name)
    with (STATE/'capture.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);asyncio.run(main())
