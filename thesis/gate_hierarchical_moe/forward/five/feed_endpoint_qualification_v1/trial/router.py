"""Read-only input fan-in. The live v3 feature clock supplies S eligibility."""
import contextlib,json,os,select,socket,sqlite3,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from collect45 import PRIVATE,guard
from policies import BASE
sys.path.append(str(BASE/'host'))
from continuity import FeatureClock
DB=BASE/'operations_20270101/state/capture.sqlite3'
def ro(p):
    db=sqlite3.connect(p.as_uri()+'?mode=ro',uri=True,timeout=.02);db.execute('pragma query_only=ON');return db
class Cursor:
    def __init__(self,key,start):
        self.key=key;self.last=start-100;self.next_min=(start+59999)//60000*60000
        self.old=None;self.epoch=None;self.gen=None;self.tracker=None;self.dbs={}
        self.mem=sqlite3.connect(':memory:');self.n=0
    def load(self,end):
        rows=[]
        for k in (['D','D2'] if self.key=='D' else [self.key]):
            p=DB if k=='A' else PRIVATE/(k+'.db')
            if not p.exists():continue
            if k not in self.dbs:self.dbs[k]=ro(p)
            if k=='A':sql='select t,capture_ns,stream,epoch,quote from frame'
            else:sql="select t,captured,'"+k+"',epoch,q from frame"
            rows.extend(self.dbs[k].execute(sql+' where t>? and t<=? order by t limit 1200',(self.last,end)))
        rows.sort(key=lambda r:r[0])
        return rows
    def step(self,row):
        t,cap,session,ep,raw=row
        if t<=self.last or not t*10**6<=cap<(t+100)*10**6:raise ValueError('invalid evidence chronology')
        if session!=self.gen:
            self.gen=session;self.n+=1;self.tracker=FeatureClock([0.]*3,[1.]*3,self.mem,str(self.n))
        if (session,ep)!=self.epoch or self.last<t-100:self.old=None
        self.epoch=(session,ep);q=json.loads(raw) if raw else None
        if q is not None:
            if not q['exchange_ms']<=q['receive_ms']<=t:raise ValueError('future book')
            self.old=q
        if self.key!='A' and q is None:self.old=None
        # A stores NULL after two seconds; only reuse a previously received book
        # on the very same recorder/connection, inside this feature-only limit.
        feature=self.old if self.old and t-self.old['exchange_ms']<=10000 else None
        fresh=q if q and t-q['exchange_ms']<=2000 else None
        self.tracker.frames={t:((session,ep),fresh,0,0)}
        strict=self.tracker.tick(t,fresh) is not None
        self.last=t
        return [self.key,session,t,feature,strict,cap,bool(fresh and not fresh.get('capture_entry_veto'))]
    def missing(self,t):return [self.key,self.gen or 'unstarted',t,None,False,None,False]
def main():
    os.umask(0o077);plan=json.loads((PRIVATE/'window.json').read_text());guard()
    start,end=plan['start'],plan['end']
    curs={k:Cursor(k,start) for k in 'CDBA'}
    tx,rx=socket.socketpair(socket.AF_UNIX,socket.SOCK_SEQPACKET)
    out=os.open(PRIVATE/'forecast.jsonl',os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);rd,wr=os.pipe()
    proc=subprocess.Popen([sys.executable,'-IB',str(HERE/'forecast.py'),str(rx.fileno()),str(out),str(wr)],pass_fds=(rx.fileno(),out,wr))
    rx.close();os.close(out);os.close(wr)
    try:
        if not select.select([rd],[],[],45)[0] or os.read(rd,1)!=b'R':raise RuntimeError('model worker unavailable')
        last_guard=0
        while any(c.next_min<end for c in curs.values()):
            now=time.time_ns()//1000000
            if now-last_guard>=5000:guard();last_guard=now
            for c in curs.values():
                for row in c.load(min(now,end-1)):
                    while c.next_min<row[0]:
                        tx.send(json.dumps(c.missing(c.next_min)).encode());c.next_min+=60000
                    packet=c.step(row)
                    if row[0]==c.next_min:
                        tx.send(json.dumps(packet).encode());c.next_min+=60000
                if now>c.next_min+1100 and now>end and c.next_min<end:
                    tx.send(json.dumps(c.missing(c.next_min)).encode());c.next_min+=60000
            if proc.poll() is not None:raise RuntimeError('forecast worker stopped')
            phase=now%60000
            time.sleep(.003 if phase>59900 or phase<1150 else .09)
        tx.send(b'END')
        if proc.wait(timeout=10):raise RuntimeError('forecast worker failed')
    finally:
        tx.close();os.close(rd)
        if proc.poll() is None:proc.wait(timeout=10)
if __name__=='__main__':main()
