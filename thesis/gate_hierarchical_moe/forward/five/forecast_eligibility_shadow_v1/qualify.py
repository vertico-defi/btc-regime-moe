"""Connected offline qualification using the reviewed shadow evidence and isolated fault fixtures."""
import contextlib,copy,hashlib,io,json,os,queue,shutil,socket,sqlite3,subprocess,sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from compact import Archive,LIMITS,records
from endpoint import Endpoint
from analysis import full,prefix
from transport import FrameRouter
def negative(f):
    try:f()
    except (ValueError,OSError,EOFError):return
    raise AssertionError('unsafe condition accepted')
def compact_measure(work):
    folder=PRIOR/'private/shadow-public';sizes={}
    for name in ('input','offers','timings','feed'):
        orig=folder/(name+'.jsonl')
        with tempfile.TemporaryFile(dir=work) as f,orig.open('rb') as src:
            a=Archive(f,LIMITS[name]);h=hashlib.sha256();n=0
            for line in src:h.update(line);a.put(line);n+=1
            a.finish();f.seek(0);ind=hashlib.sha256();count=0
            for line in records(f):ind.update(line);count+=1
            require(ind.digest()==h.digest() and count==n,'non-lossless compact evidence')
            sizes[name]=dict(rows=n,original_bytes=orig.stat().st_size,compact_bytes=a.size)
    with tempfile.TemporaryFile(dir=work) as f:
        a=Archive(f,10000);a.put(b'["first"]\n');a.flush();boundary=f.tell();a.put(b'["second"]\n');a.finish();f.seek(0);raw=f.read()
        require(list(records(io.BytesIO(raw[:boundary+5]),True))==[b'["first"]\n'],'partial recovery')
        negative(lambda:list(records(io.BytesIO(raw[:boundary+5]))))
        corrupt=bytearray(raw);corrupt[18]^=2
        negative(lambda:list(records(io.BytesIO(corrupt),True)))
        negative(lambda:list(records(io.BytesIO(raw+b'x'))))
        with tempfile.TemporaryFile(dir=work) as t:
            tiny=Archive(t,20);tiny.put(b'{}\n');negative(tiny.finish)
    return sizes
def clock_tests():
    from features import Clock
    model=models();e=Endpoint(model);base=1800000000000
    def q(t,i):
        return dict(bid=str(100+i),ask=str(102+i),bid_size='1',ask_size='2',mid=str(101+i),exchange_ms=t-5,receive_ms=t-2,id=i)
    for i in range(31):
        t=base+i*60000;b=q(t,i);a=e.step('one',t,t*10**6,b)
    require(set(a['predictions'])==set(ROSTER) and a['reset'],'endpoint warmup')
    t+=60000;b=q(t,31);b['bid_size']=None
    d=e.step('one',t,t*10**6,b);require(set(d['predictions'])==set(ROSTER[:-1]) and not d['reset'],'price-only when L1 missing')
    t+=60000;b=q(t,32);d=e.step('one',t,t*10**6,b);require('REG' not in d['predictions'] and not d['reset'],'previous L1 required')
    t+=60000;d=e.step('one',t,t*10**6,q(t,33));require('REG' in d['predictions'] and not d['reset'],'independent emission continuity')
    negative(lambda:e.step('one',t,t*10**6,q(t,33)))
    t+=60000;require(not e.step('two',t,t*10**6,q(t,34))['price_window'],'session fence')
    negative(lambda:e.step('one',t,t*10**6,q(t,34)))
    t+=60000;negative(lambda:e.step('two',t,(t+100)*10**6,q(t,35)))
    b=q(t,35);b['receive_ms']=t+1;negative(lambda:Endpoint(models()).step('new',t,t*10**6,b))
    b=q(t,35);b['exchange_ms']=t-2001;negative(lambda:e.step('three',t,t*10**6,b))
    return dict(partial_L1=True,same_session=True,gap_and_reset=True,future_and_stale_rejected=True,duplicate_rejected=True)
def route_tests():
    class Full:
        def send(self,*a):raise BlockingIOError
    class Ack:value=-1
    s,r=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
    try:
        fifo=queue.Queue(1);router=FrameRouter(fifo,Full(),s,'strict-session');f=('id',0,60000,60000*10**6,None)
        router.offer(f,1,Ack());receipt=r.recv(32768);route=r.recv(32768)
        require(fifo.get_nowait()==f and json.loads(route.split(b'\0')[1])[-1] is False,'optional lag propagated to strict')
        fifo.put_nowait(f);negative(lambda:router.offer(f,1,Ack()))
    finally:s.close();r.close()
def main():
    from verify import settings
    settings();work=HERE/'private'/('qualification-'+str(time.time_ns()));work.mkdir(mode=0o700)
    summary={}
    for mode,count in [('fixture',40),('accelerated',37201),('interrupted',19000)]:
        cmd=[sys.executable,'-IB',str(HERE/'runtime.py'),mode,str(work/mode),str(count),'0']
        p=subprocess.run(cmd,env=dict(os.environ,FORECAST24_PARENT=str(os.getpid())))
        if mode=='interrupted':
            require(p.returncode!=0,'injected interruption not observed')
            result=prefix(work/mode)
            require(result==prefix(work/mode) and result['durable_fill_ledgers_verified']==5,'repeatable read-only recovery')
            require(result['fully_proved_common_slots']>=18001 and result['strict_decisions']>0 and result['E_rows']>=31,'insufficient verified interruption prefix')
        else:
            require(p.returncode==0,'connected '+mode+' failed')
            result=full(work/mode)
            if mode=='accelerated':
                require(result['paired_eligible'].get('E_only',0)>0 and result['parity']['common']>=2 and result['E_queue_drops']==0,'paired qualification coverage')
        summary[mode]=result
        print(mode,result,flush=True)
    summary['clock_tests']=clock_tests();route_tests();summary['backpressure_isolation']=True
    from boundary_tests import replay_retained,guards,full_socket
    summary['accepted_public_replay']=replay_retained(work)
    summary['guard_faults']=guards();summary['kernel_backpressure']=full_socket()
    summary['compact']=compact_measure(work)
    shadow=PRIOR/'private/shadow-public'
    source_db=shadow/'fixture/tmp/synthetic/shadow/paper.sqlite3'
    basis=sum(v['compact_bytes'] for v in summary['compact'].values())+source_db.stat().st_size
    e_bytes=(work/'accelerated/forecasts.elz').stat().st_size
    # Charge all 1,440 prospective forecasts at the measured eligible-row rate, rounded upwards.
    frame_samples=sum(1 for _ in records((work/'accelerated/forecasts.elz').open('rb')))
    projection=basis*12+1440*((e_bytes+max(1,summary['accelerated']['paired_eligible'].get('both',0)+summary['accelerated']['paired_eligible'].get('E_only',0))-1)//max(1,summary['accelerated']['paired_eligible'].get('both',0)+summary['accelerated']['paired_eligible'].get('E_only',0)))
    summary['storage']=dict(measured_journal_bytes=source_db.stat().st_size,fixture_forecast_bytes=e_bytes,fixture_forecast_rows=frame_samples,
                            measured_projection_bytes=projection,prior_allocated=allocated(PRIOR),separate_budget=640*MIB)
    write_new(work/'qualification.json',summary)
    print('QUALIFIED',str(work),flush=True)
if __name__=='__main__':main()
