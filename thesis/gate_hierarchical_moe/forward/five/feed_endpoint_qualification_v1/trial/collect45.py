"""Bounded public-only comparison. Each stream has its own process and evidence files."""
import asyncio,collections,gzip,json,os,resource,shutil,signal,sqlite3,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from feeds import Adapter,CHANNEL,PAYLOAD,PROJECT
PRIVATE=HERE/'private'
URL='wss://api.gateio.ws/ws/v4/'
def now():return time.time_ns()//1000000
def dump(p,v):
    tmp=p.with_suffix('.next');tmp.write_text(json.dumps(v));tmp.replace(p)
def guard():
    mem=int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))
    if mem<4*1024**2 or shutil.disk_usage(HERE).free<33854097518+256*2**20:raise RuntimeError('host reserve')
    for kind,limits in [('io',(20,5)),('memory',(5,1))]:
        for row,lim in zip((Path('/proc/pressure')/kind).read_text().splitlines(),limits):
            if float(row.split()[1].split('=')[1])>=lim:raise RuntimeError(kind+' pressure')
    if sum(f.stat().st_size for f in PRIVATE.iterdir() if f.is_file())>210*2**20:raise RuntimeError('trial evidence limit')
async def run(key,start,end):
    sys.path.append(str(PROJECT/'experiments/gate_moe_forward_five/src'))
    from trusted_vendor import ensure
    ensure()
    from websockets.asyncio.client import connect
    wire=key[0]
    stats=collections.Counter();rx=collections.deque(maxlen=4096);epoch=0
    cpu0=time.process_time();last=None
    db=sqlite3.connect(PRIVATE/(key+'.db'))
    db.execute('pragma journal_mode=WAL');db.execute('pragma synchronous=FULL')
    db.execute('create table frame(t integer primary key, captured integer, epoch integer, q text)')
    db.execute('pragma max_page_count=6144')
    while now()<start:await asyncio.sleep(min(.5,(start-now())/1000))
    def record(rawlog,stamp,out,body):rawlog.write((json.dumps([stamp,epoch,out,body],separators=(',',':'))+'\n').encode())
    with gzip.open(PRIVATE/(key+'.jsonl.gz'),'xb',compresslevel=1) as rawlog:
        async def receive():
            nonlocal epoch
            delay=1
            while now()<end:
                epoch+=1;adapter=Adapter(wire)
                rx.append((now(),epoch,None))
                try:
                    async with connect(URL,proxy=None,open_timeout=15,close_timeout=2,ping_interval=15,ping_timeout=15,max_queue=128,max_size=262144) as ws:
                        await ws.send(json.dumps(dict(channel=CHANNEL[wire],event='subscribe',time=int(time.time()),payload=PAYLOAD[wire])))
                        while now()<end:
                            async with asyncio.timeout(6):raw=await ws.recv()
                            stamp=(time.time_ns()+999999)//1000000
                            if stamp>=end:return
                            stats['raw']+=1;stats['payload_bytes']+=len(raw.encode() if isinstance(raw,str) else raw)
                            try:
                                msg=json.loads(raw);out,book=adapter.accept(msg,stamp)
                            except Exception as exc:
                                out='reject:'+type(exc).__name__+':'+str(exc);stats[out]+=1;record(rawlog,stamp,out,raw);raise
                            record(rawlog,stamp,out,raw);stats[out]+=1
                            if book:
                                if len(rx)==rx.maxlen:raise RuntimeError('capture input overflow')
                                rx.append((stamp,epoch,book));delay=1
                except (OSError,ValueError,TypeError,KeyError,TimeoutError,ArithmeticError) as exc:
                    why=type(exc).__name__+':'+str(exc)
                except Exception as exc:
                    if isinstance(exc,RuntimeError):raise
                    why=type(exc).__name__+':'+str(exc)
                rx.append((now(),epoch,None));stats['disconnect']+=1;record(rawlog,now(),'disconnect',why)
                await asyncio.sleep(delay);delay=min(30,2*delay)
        task=asyncio.create_task(receive())
        try:
            t=start;last_epoch=0
            while t<end:
                await asyncio.sleep(max(0,(t-now())/1000))
                cap=time.time_ns()
                if cap//10**6>=end:break
                t=cap//100000000*100
                if task.done():task.result();raise RuntimeError('reader ended early')
                while rx and rx[0][0]<=t:_,last_epoch,last=rx.popleft()
                q=last if last and t-last['exchange_ms']<=10000 else None
                db.execute('insert into frame values(?,?,?,?)',(t,cap,last_epoch,json.dumps(q,separators=(',',':')) if q else None))
                if t%1000<=100 or t%60000==0:db.commit()
                if t//5000!=(t-100)//5000:
                    guard();rawlog.flush();u=resource.getrusage(resource.RUSAGE_SELF)
                    dump(PRIVATE/(key+'.status'),dict(slot=t,epoch=epoch,stats=stats,cpu=time.process_time()-cpu0,rss=u.ru_maxrss))
                t+=100
        finally:
            task.cancel();await asyncio.gather(task,return_exceptions=True);db.commit();db.close()
            dump(PRIVATE/(key+'.end'),dict(ended=now(),epoch=epoch,stats=stats,cpu=time.process_time()-cpu0,rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
if __name__=='__main__':
    os.umask(0o077);p=json.loads((PRIVATE/'window.json').read_text())
    asyncio.run(run(sys.argv[1],p['start'],p['end']))
