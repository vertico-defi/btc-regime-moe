"""One-way, forecast-only reader for the authenticated independent recorder."""
import fcntl,hashlib,json,math,os,resource,select,shutil,socket,sqlite3,subprocess,sys,time,zlib
from contextlib import closing,contextmanager
from pathlib import Path
HERE=Path(__file__).resolve().parent
H=HERE.parent
sys.path[:0]=[str(HERE),str(H/'host'),str(H/'eligibility24_20261231')]
LIMIT=128*1024**2
UNIT='gate-five-feature-forecasts.service'
STORE=H/'operations_20270101/state/endpoint-forecasts'
NAMES=('E','F10')
def require(test,reason):
    if not test:raise RuntimeError(reason)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def encode(x):return json.dumps(x,separators=(',',':'),sort_keys=True,allow_nan=False).encode()
def checkpoint_input(rows,t):
    """Use only the last genuine book proved by an uninterrupted same-epoch suffix."""
    final=rows.get(t)
    if final is None:return None,None
    generation=final[0][0]
    for slot in range(t,t-10001,-100):
        frame=rows.get(slot)
        if frame is None or frame[0]!=final[0]:break
        q=frame[1]
        if q is not None:
            require(q['exchange_ms']<=q['receive_ms']<=slot<=q['exchange_ms']+2000,'bad original frame')
            return generation,q if t-q['exchange_ms']<=10000 else None
    return generation,None
def ledger(db):
    db.execute('pragma synchronous=FULL')
    db.execute('pragma max_page_count='+str((LIMIT-4*1024**2)//4096))
    db.execute('create table if not exists observation(t integer primary key, digest text not null, record blob not null)')
    require(db.execute('pragma quick_check').fetchall()==[('ok',)],'forecast evidence integrity')
def put(db,record):
    raw=encode(record)
    db.execute('insert into observation values(?,?,?)',(record['t'],hashlib.sha256(raw).hexdigest(),zlib.compress(raw)))
    db.commit()
def recent(db):
    rows=[]
    for t,d,b in db.execute('select * from observation order by t desc limit 31'):
        raw=zlib.decompress(b);v=json.loads(raw)
        require(hashlib.sha256(raw).hexdigest()==d and v['t']==t and t%60000==0,'invalid retained endpoint')
        rows.append(v)
    return rows[::-1]
def restore(engines,history):
    for entry in history:
        for name,p in engines.items():p.step(entry['session'],entry['t'],entry['book'],False,forecast=False)
    # A missing immediately preceding emission makes the frozen filter reset.
    if history:
        import numpy as np
        for name,p in engines.items():
            state=history[-1]['outputs'][name].get('state')
            if state is None:p.model.hmm.t=p.model.hmm.q=None
            else:
                q=np.array(state);require(q.shape==(6,) and np.all(q>=0) and abs(q.sum()-1)<1e-12,'invalid saved HMM')
                p.model.hmm.q=q;p.model.hmm.t=history[-1]['t']
def child(rx,tx,ready):
    from forecast_policies import Policy
    from five_models import load
    from scorer import restrict
    model=load();test=Policy('E',model)
    for i in range(31):
        t=i*60000;test.step('warm',t,dict(exchange_ms=t,receive_ms=t,bid='1',ask='3',mid='2',bid_size='3',ask_size='4'),False)
    engines={n:Policy(n,model) for n in NAMES}
    restrict(rx,tx,ready)
    for operation in (lambda:os.open('/dev/null',os.O_WRONLY),lambda:socket.socket()):
        try:operation()
        except PermissionError:pass
        else:raise RuntimeError('forecast isolation failed')
    os.write(ready,b'R');os.close(ready)
    # Bootstrap in individually bounded packets so retained evidence never exceeds the socket MTU.
    bootstrap=[]
    while True:
        packet=os.read(rx,65536)
        if packet==b'END':return
        require(bool(packet),'input pipe closed')
        msg=json.loads(packet);kind=msg[0]
        if kind=='prior':
            require(bootstrap is not None and len(bootstrap)<31,'invalid history packet');bootstrap.append(msg[1]);continue
        if kind=='ready':
            require(bootstrap is not None,'duplicate bootstrap')
            restore(engines,bootstrap);bootstrap=None;os.write(tx,b'R');continue
        require(bootstrap is None and kind=='origin','unready forecast')
        _,session,t,q=msg;result={}
        for name,p in engines.items():
            out=p.step(session,t,q,False);out['finished_ns']=time.time_ns();result[name]=out
        raw=encode(result);require(len(raw)<65536 and os.write(tx,raw)==len(raw),'forecast result truncated')
@contextmanager
def worker(history):
    inp,rx=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
    tx,out=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET);rd,wr=os.pipe()
    pid=subprocess.Popen([sys.executable,'-IB',str(Path(__file__).resolve()),'child',str(rx.fileno()),str(tx.fileno()),str(wr)],
                         pass_fds=(rx.fileno(),tx.fileno(),wr));rx.close();tx.close();os.close(wr)
    try:
        require(select.select([rd],[],[],45)[0] and os.read(rd,1)==b'R','unavailable restricted worker')
        for r in history:
            item={k:r[k] for k in ('session','t','book')}
            item['outputs']={n:{'state':r['outputs'][n].get('state')} for n in NAMES}
            inp.sendall(encode(['prior',item]))
        inp.sendall(encode(['ready']));out.settimeout(4)
        require(out.recv(2)==b'R','history synchronization')
        def score(session,t,q):
            inp.sendall(encode(['origin',session,t,q]));return json.loads(out.recv(65536))
        yield score
    finally:
        try:inp.send(b'END')
        except OSError:pass
        inp.close();out.close();os.close(rd);pid.wait(timeout=8)
def capacity():
    mem=int(next(row.split()[1] for row in Path('/proc/meminfo').read_text().splitlines() if row.startswith('MemAvailable:')))
    require(mem>=4*1024**2,'forecast memory reserve')
    for key,limits in [('io',(20,5)),('memory',(5,1))]:
        for row,lim in zip((Path('/proc/pressure')/key).read_text().splitlines(),limits):
            require(float(row.split()[1].split('=')[1])<lim,'forecast pressure hold')
    require(shutil.disk_usage(HERE).free>=33854097518+32*1024**2,'operating reserve')

def endpoint_frames(reader,target,now=lambda:time.time_ns()//1000000,wait=time.sleep):
    # A commit can publish an entire batch, including previously invisible predecessors.
    # Prove the suffix from one consistent SELECT after the origin becomes visible.
    while True:
        rows=reader.rows(target-10000,target)
        if target in rows or now()>=target+50:return rows
        wait(.002)

def observe(reader,db,stop,until=None,authorize=lambda:None):
    capacity()
    history=recent(db);last=history[-1]['t'] if history else 0
    with worker(history) as score:
        now=time.time_ns()//1000000;target=(now//60000+1)*60000
        require(target>last,'regressing forecast schedule')
        while not stop() and (until is None or target<until):
            while time.time_ns()//1000000<target-300:
                if stop():return
                time.sleep(min(.5,max(0,(target-300)/1000-time.time())))
            capacity();available=authorize() is not False
            if available:reader.owner()
            while time.time_ns()//1000000<target:
                if stop():return
                time.sleep(min(.01,max(0,target/1000-time.time())))
            at=time.time_ns()//1000000
            require(at>=target,'regressing wall clock')
            if at-target>=60000:target=at//60000*60000
            require(shutil.disk_usage(HERE).free>=33854097518+32*1024**2,'operating reserve')
            rows=endpoint_frames(reader,target) if available else {}
            session,q=checkpoint_input(rows,target)
            session=session or (history[-1]['session'] if history else 'no-source')
            outputs=score(session,target,q)
            record=dict(session=session,t=target,book=q,outputs=outputs,scope='forecast-only')
            put(db,record);history=[record];target+=60000
def production():
    # The enrollment grant resolves these same frozen modules on cold start.
    scientific=H.parents[1]/'experiments'
    sys.path.extend(str(scientific/n/'src') for n in ('gate_moe_forward_five','gate_moe_forward_expanded'))
    import cutover as c
    g=c.Grant(c.AUTH);g.allow('open_recovery')
    p=json.loads((HERE/'release.json').read_bytes())
    require(g.amendment['release_sha256']==sha(HERE/'release.json') and
            p['auxiliary']=={str(k):sha(Path(k)) for k in p['auxiliary']},'unbound forecast release')
    es=c.show('gate-five-capture.service')
    require(es['LoadState']=='loaded','missing recorder unit')
    st=c.show(UNIT);require(st['MainPID']==str(os.getpid()) and not st['DropInPaths'] and st['NeedDaemonReload']=='no' and
        st['FragmentPath']==str(Path.home()/'.config/systemd/user'/UNIT) and sha(Path(st['FragmentPath']))==sha(HERE/UNIT),'forecast unit identity')
    from continuity import Captures
    STORE.mkdir(mode=0o700,exist_ok=True)
    require(STORE.resolve()==STORE and STORE.stat().st_uid==os.getuid() and not STORE.stat().st_mode&0o077,'forecast output directory')
    import signal
    stopping=[]
    signal.signal(signal.SIGTERM,lambda *_:stopping.append(True))
    lockpath=STORE/'writer.lock'
    require(lockpath.resolve()==lockpath and (not lockpath.exists() or lockpath.stat().st_nlink==1),'forecast lock identity')
    with lockpath.open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        dbpath=STORE/'forecast.sqlite3'
        require(dbpath.resolve()==dbpath and (not dbpath.exists() or dbpath.stat().st_nlink==1),'forecast output identity')
        with closing(sqlite3.connect(dbpath)) as db:
            ledger(db);reader=Captures()
            def authorized():
                g.allow('supervise')
                require(g.amendment['release_sha256']==sha(HERE/'release.json'),'changed authorization')
                capture=c.show('gate-five-capture.service')
                require(not capture['DropInPaths'] and capture['NeedDaemonReload']=='no' and
                        sha(Path(capture['FragmentPath']))==sha(HERE/'gate-five-capture.service'),'recorder binding changed')
                if capture['MainPID']=='0' and capture['ActiveState'] in ('inactive','failed','activating'):return False
                return True
            try:observe(reader,db,lambda:bool(stopping),authorize=authorized)
            finally:reader.db.close()
if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1:2]==['child']:child(*map(int,sys.argv[2:]))
    elif not sys.argv[1:]:production()
    else:raise SystemExit(2)
