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
STATE=HOME.parent/'operations_20270101/state'
DB=STATE/'capture.sqlite3'
VER='five-public-capture/3'
def require(ok,reason):
    if not ok:raise RuntimeError(reason)
class StreamTape(BoundedTape):
    def __init__(self):
        super().__init__(128);self.connection=0
    def invalidate(self,t):
        self.connection+=1
        super().invalidate(t)
def health(folder,limit):
    mem=int(next(s.split()[1] for s in Path('/proc/meminfo').read_text().splitlines() if s.startswith('MemAvailable:')))
    psi={}
    for name in ('memory','io'):
        psi[name]=tuple(float(row.split()[1].split('=')[1]) for row in Path('/proc/pressure',name).read_text().splitlines())
    swap=tuple(int(line.split()[1]) for line in Path('/proc/vmstat').read_text().splitlines() if line.startswith(('pswpin ','pswpout ')))
    return dict(available_kib=mem,free=shutil.disk_usage(folder).free,
                store=sum(p.stat().st_size for p in folder.glob('capture.sqlite3*')),limit=limit,
                memory=psi['memory'],io=psi['io'],swap=swap)

def hard_reason(s):
    if s['free']<RESERVE+32*1024**2:return 'storage_floor'
    if s['store']>s['limit']-8*1024**2:return 'store_cap'
    if not (0<=s['memory'][0]<5 and 0<=s['memory'][1]<1):return 'memory_pressure'
    if not (0<=s['io'][0]<20 and 0<=s['io'][1]<5):return 'io_pressure'
    return None

def resources(folder,limit):
    s=health(folder,limit)
    return hard_reason(s) is None and s['available_kib']>=4*1024**2

class CaptureAdmission:
    """Five seconds maximum collection-only under a narrow, measured memory dip."""
    def __init__(self):
        self.previous_swap=None
        self.low_since=self.last_dip=self.first_healthy=None
        self.samples=0;self.blocked=False;self.previous_time=None
    def observe(self,s,now,sink_ok):
        reason=hard_reason(s)
        if reason:raise RuntimeError('capture guard '+reason)
        low=s['available_kib']<4*1024**2
        if low or self.blocked:
            if self.previous_time is None or not 0<now-self.previous_time<=1.5 or not sink_ok:
                raise RuntimeError('capture guard sink_health')
            if len(s['swap'])!=2 or self.previous_swap!=s['swap']:raise RuntimeError('capture guard swap')
            if not (s['memory'][0]<1 and s['memory'][1]<.5):raise RuntimeError('capture guard memory_pressure')
            if not (s['io'][0]<5 and s['io'][1]<1):raise RuntimeError('capture guard io_pressure')
        if low:
            if s['available_kib']<3840*1024:raise RuntimeError('capture guard memory_floor')
            if self.low_since is None:
                if self.last_dip is not None and now-self.last_dip<=10:raise RuntimeError('capture guard memory_repeat')
                self.low_since=now
            if now-self.low_since>=5:raise RuntimeError('capture guard memory_duration')
            self.last_dip=now
            self.blocked=True;self.first_healthy=None;self.samples=0
        elif self.blocked:
            self.low_since=None
            if self.first_healthy is None:self.first_healthy=now
            self.samples+=1
            if self.samples>=3 and now-self.first_healthy>=6:self.blocked=False
        self.previous_time=now;self.previous_swap=s['swap']
        return self.blocked

class PublicationGate:
    """Suspend delivery during a short hard-floor breach, retaining the bounded reader."""
    def __init__(self):
        self.admission=CaptureAdmission()
        self.paused=None
        self.last_pause=None
        self.rejoined=None
    def update(self,s,now,sink_ok):
        a=self.admission
        if self.paused is not None:
            reason=hard_reason(s)
            if reason:raise RuntimeError('capture guard '+reason)
            if s['available_kib']<2*1024**2:raise RuntimeError('capture guard memory_floor')
            if a.previous_swap!=s['swap']:raise RuntimeError('capture guard swap')
            if not (s['memory'][0]<1 and s['memory'][1]<.5):raise RuntimeError('capture guard memory_pressure')
            if not (s['io'][0]<5 and s['io'][1]<1):raise RuntimeError('capture guard io_pressure')
            if now-self.paused['since']>10:raise RuntimeError('capture guard memory_duration')
            self.paused['minimum_kib']=min(self.paused['minimum_kib'],s['available_kib'])
            if s['available_kib']<4*1024**2:return 'pause'
            self.last_pause=self.paused
            self.paused=None;self.rejoined=now
            a.blocked=True;a.first_healthy=now;a.samples=1;a.previous_time=now
            a.previous_swap=s['swap'];a.low_since=None;a.last_dip=now
            return 'rejoin'
        # An empty persistence queue is expected immediately after a suspension.
        # The first new real book must reach disk before this allowance expires.
        grace=self.rejoined is not None and 0<=now-self.rejoined<.75
        try:restricted=a.observe(s,now,sink_ok or grace)
        except RuntimeError as err:
            if (str(err) not in ('capture guard memory_floor','capture guard memory_duration','capture guard memory_repeat')
                    or s['available_kib']<2*1024**2 or not sink_ok
                    or a.previous_swap!=s['swap'] or a.previous_time is None or now-a.previous_time>1.5):
                raise
            self.paused=dict(since=now,minimum_kib=s['available_kib'],reason=str(err))
            return 'pause'
        return 'veto' if restricted else 'allow'

class Sink(threading.Thread):
    def __init__(self,path,limit=CAP):
        super().__init__(name='capture-persistence');self.path=path;self.limit=limit
        self.frames=queue.Queue(128);self.last_commit_ns=None;self.error=None;self.closing=threading.Event()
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
                    self.last_commit_ns=time.monotonic_ns()
            finally:db.close()
        except BaseException as exc:self.error=exc
async def record(connect,path=DB,stop=None,limit=CAP,guard=resources,meter=health):
    stop=asyncio.Event() if stop is None else stop
    sink=Sink(path,limit);tape=StreamTape();stats=dict(accepted=0,reconnects=0);active={}
    stream=uuid.uuid4().hex;reader_stop=asyncio.Event()
    require(guard(path.parent,limit),'capture headroom')
    sink.start()
    reader=asyncio.create_task(collect(tape,connect,reader_stop,active,stats))
    target=(now_ms()//100+1)*100;next_guard=0
    gate=PublicationGate();mode="allow";veto=None;pause_note=None;waiting_fresh=None
    try:
        while not stop.is_set():
            await asyncio.sleep(max(0,(target*1000000-time.time_ns())/1e9))
            if sink.error:raise sink.error
            if reader.done():reader.result();raise RuntimeError('public reader stopped')
            require(not tape.exhausted,'bounded input overflow')
            if time.monotonic()>=next_guard:
                s=meter(path.parent,limit);now=time.monotonic()
                sink_ok=(sink.last_commit_ns is not None and 0<=time.monotonic_ns()-sink.last_commit_ns<300_000_000 and sink.frames.qsize()<32)
                mode=gate.update(s,now,sink_ok)
                if mode=='pause' and 'first_slot' not in gate.paused:
                    gate.paused['first_slot']=now_ms()//100*100
                if mode=='rejoin':
                    # Discard everything buffered through the unsafe period. Only
                    # a post-recovery receipt may re-open observed-price delivery.
                    waiting_fresh=now_ms();tape.invalidate(waiting_fresh)
                    pause_note=dict(first_slot=gate.last_pause['first_slot'],rejoin_ms=waiting_fresh,
                                    minimum_kib=gate.last_pause['minimum_kib'],reason=gate.last_pause['reason'])
                if mode in ('veto','rejoin'):
                    veto=dict(available_kib=s['available_kib'],memory=s['memory'],io=s['io'],swap=s['swap'],sample_ns=time.time_ns())
                else:veto=None
                next_guard=now+.25
            slot=now_ms()//100*100
            require(slot>=target-100,'capture clock regression')
            if slot<target:continue
            q=tape.at(slot);cap=time.time_ns()
            if mode=='pause':
                target=slot+100
                continue
            if waiting_fresh is not None:
                if q is None or q['receive_ms']<waiting_fresh:
                    if slot-waiting_fresh<500:
                        target=slot+100
                        continue
                    q=None
                else:
                    q=dict(q,capture_pause=pause_note);waiting_fresh=None;pause_note=None
            if q is not None and veto is not None:q=dict(q,capture_entry_veto=veto)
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
