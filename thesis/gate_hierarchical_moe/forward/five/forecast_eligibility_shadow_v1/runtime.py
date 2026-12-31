"""One strict shadow writer, independent capture, isolated E worker and bounded evidence sink."""
import asyncio,contextlib,json,multiprocessing as mp,os,queue,resource,select,socket,subprocess,sys,time,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE,ROOT,PRIOR,MIB,encoded,models,paths,require,write_new,bind_parent
from transport import FrameRouter,record,send,sink
paths()
import arm
def producer(mode,meta,fifo,sock,audit,ack,stop,folder,session_pipe,owner):
    bind_parent(owner)
    require(session_pipe.poll(15),'writer session handshake')
    meta['session']=session_pipe.recv();session_pipe.close()
    from shadow_trial import LocalConnection
    if mode=='public':
        from trusted_vendor import ensure
        ensure()
        from websockets.asyncio.client import connect
        from public_client import URL
        def factory(url,**opts):
            require(url==URL=='wss://api.gateio.ws/ws/v4/','unexpected venue')
            return connect(url,proxy=None,**opts)
    else:factory=LocalConnection()
    while arm.wall()<meta['start']-300 and not stop.is_set():stop.wait(.1)
    result=asyncio.run(record(factory,meta,fifo,sock,audit,ack,stop))
    write_new(folder/'source-result.json',result)
def pair():
    a,b=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
    for s in (a,b):
        s.setsockopt(socket.SOL_SOCKET,socket.SO_SNDBUF,128*1024)
        s.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,128*1024)
    return a,b
def launch_e(folder):
    tx,rx=pair();ready,notify=os.pipe()
    try:
        # Worker can only append to this already-open file once its filter is installed.
        out=os.open(folder/'forecasts.elz',os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_APPEND,0o600)
        try:
            env={k:os.environ[k] for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS','MKL_NUM_THREADS')}
            env['FORECAST24_PARENT']=str(os.getpid())
            child=subprocess.Popen([sys.executable,'-IB',str(HERE/'scorer.py'),str(rx.fileno()),str(out),str(notify)],
                                   pass_fds=(rx.fileno(),out,notify),env=env,stdin=subprocess.DEVNULL)
        finally:os.close(out)
        os.close(notify);require(select.select([ready],[],[],25)[0] and os.read(ready,1)==b'R','E failed to establish restricted role')
        return tx,child
    finally:rx.close();os.close(ready)
class Virtual:
    now=0
    def __call__(self):self.now+=1000;return self.now
def run(mode,folder,count,start=None):
    accelerated=mode in ('accelerated','interrupted')
    from live_risk import LiveRisk
    from host_health import Health
    from book import Tape
    from five_pilot_plan import evaluate
    from verify import settings
    settings();model=models();folder.mkdir(mode=0o700,exist_ok=False)
    ctx=mp.get_context('fork');stop=ctx.Event();ack=ctx.Value('q',-1)
    strict=ctx.Queue(8);virtual=Virtual();procs=[];writer=None
    audit,rx=pair()
    scribe=ctx.Process(target=sink,args=(rx,folder,os.getpid()));scribe.start();procs.append(scribe);rx.close()
    scorer=eproc=None
    try:
        scorer,eproc=launch_e(folder)
        if start is None:
            start=((arm.wall()//60000)*60000 if accelerated else ((arm.wall()+4000)//60000+1)*60000-2000)
        require(mode!='public' or (start%60000==0 and arm.wall()<start-2000 and count==864000),'public interval')
        meta=dict(start=start,count=count,generation=uuid.uuid4().hex,mode=mode)
        write_new(folder/'run.json',meta)
        root=folder/'fixture'
        if not accelerated:
            incoming,announce=ctx.Pipe(duplex=False)
            cap=ctx.Process(target=producer,args=(mode,meta,strict,scorer,audit,ack,stop,folder,incoming,os.getpid()))
            cap.start();procs.append(cap)
        kwargs={}
        if accelerated:kwargs['clock']=virtual
        if mode=='public':
            resource.setrlimit(resource.RLIMIT_FSIZE,(192*MIB,192*MIB))
        scientific_clock=virtual if accelerated else time.time_ns
        infer=model.infer;compute=[]
        def measured(row):
            compute.append(scientific_clock())
            try:return infer(row)
            finally:compute.append(scientific_clock())
        model.infer=measured
        writer=arm.Writer(root,root/'tmp/synthetic/shadow',meta['generation'],start,model,**kwargs)
        page=writer.j.db.execute('pragma page_size').fetchone()[0]
        writer.j.db.execute('pragma max_page_count='+str(192*MIB//page))
        require(writer.j.db.execute('pragma synchronous').fetchone()[0]==2,'durability setting')
        session=writer.j.db.execute('select id from sessions').fetchone()[0]
        write_new(folder/'ownership.json',dict(generation=meta['generation'],session=session,writer=os.getpid(),scorer=eproc.pid))
        if not accelerated:announce.send(session);announce.close();incoming.close()
        risk=LiveRisk();minimum=max(32914573422,evaluate()['required_free_bytes'])+256*MIB
        monitor=Health(ROOT,minimum);initial=monitor.read();require(not initial['alerts'],'production not healthy')
        poll=0;allow=False;seen=0
        if accelerated:
            injected=queue.Queue(8);router=FrameRouter(injected,scorer,audit,session,virtual);tape=Tape()
        for seq in range(count):
            if time.monotonic()>=poll:
                host=monitor.read();require(not host['alerts'] and host['production_missed']==initial['production_missed'],'host protection')
                require(scribe.is_alive() and eproc.poll() is None,'comparison worker unavailable')
                allow=risk.update(time.monotonic(),{'alerts':[],'warnings':[]},tuple(host['swap']))['allow_new']
                poll=time.monotonic()+1
            if accelerated:
                t=start+seq*100;virtual.now=t*10**6+1000000
                if seq==18601:
                    tape.invalidate(t-1);send(audit,'input',[seen,'invalidate',t-1,(t-1)*10**6,None])
                else:
                    require(tape.accept(arm.message(seq,t-3),t-2),'fixture parse')
                    send(audit,'input',[seen,'book',t-2,(t-2)*10**6,tape.queue[-1][1]])
                seen+=1
                router.offer((meta['generation'],seq,t,virtual(),tape.at(t)),seen,ack)
                frame=injected.get_nowait();arm.ns=virtual
                if seq%12==0:time.sleep(.0015)
            else:
                while True:
                    try:frame=strict.get(timeout=.25);break
                    except queue.Empty:
                        require(cap.is_alive() and time.time_ns()//10**6<start+seq*100+10000,'capture unavailable')
            require(frame[1]==seq,'strict capture sequence')
            compute.clear();row=writer.accept(frame,allow)
            if compute:
                require(len(compute)==2 and row[9] is not None,'strict clock correlation')
                send(audit,'strict-time',[frame[2],*compute,row[9]])
            if writer.ack is not None:ack.value=(writer.ack-start)//100
            send(audit,'timings',row)
            if mode=='interrupted' and seq==18650:
                raise RuntimeError('injected disposable writer interruption')
        if not accelerated:
            cap.join(8);require(cap.exitcode==0,'capture completion')
        writer.close(True);writer=None
        write_new(folder/'final-ack.json',dict(seq=count-1,seen_ns=arm.ns()))
        scorer.settimeout(4);scorer.sendall(b'END');require(eproc.wait(8)==0,'forecast closure')
        audit.settimeout(4);audit.sendall(b'END');scribe.join(12);require(scribe.exitcode==0,'archive closure')
    finally:
        stop.set()
        if writer:writer.close(False)
        if eproc and eproc.poll() is None:eproc.terminate();eproc.wait(5)
        for child in procs:
            if child.is_alive():child.terminate()
            child.join(5)
        if scorer:scorer.close()
        audit.close()
if __name__=='__main__':
    bind_parent(int(os.environ['FORECAST24_PARENT']))
    require(os.environ.get('FORECAST24_GUARDED')=='1','use guarded entry point')
    mode,folder,count,start=sys.argv[1:]
    require(mode in ('accelerated','interrupted','fixture','public'),'unknown mode')
    if mode=='public':
        import json
        from guard import PUBLIC_START,PUBLIC_CAP
        from common import sha
        plan=HERE/'proposal.json';approval=HERE/'private/live-approval.json'
        require(Path(folder)==HERE/'private/public' and int(start)==PUBLIC_START and int(count)==864000,'public scope')
        require(json.loads(approval.read_bytes())==dict(plan_sha256=sha(plan),action='one 24-hour public-input forecast comparison',utc_start_ms=PUBLIC_START,attempts=1),'missing bound approval')
        require(json.loads((HERE/'private/launch-consumed.json').read_bytes())['plan']==sha(plan),'launch not recorded')
    run(mode,Path(folder),int(count),int(start) or None)
