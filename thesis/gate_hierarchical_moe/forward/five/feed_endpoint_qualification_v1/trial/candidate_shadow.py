"""Run the staged reader, confined scorer and private evidence writer on the existing B trial stream."""
from contextlib import closing
from pathlib import Path
import json,os,sqlite3,sys,time
HERE=Path(__file__).resolve().parent
STAGE=HERE.parent/'operations_20270102_endpoint'
sys.path[:0]=[str(HERE),str(STAGE)]
import auxiliary as a
from collect45 import guard,PRIVATE
class TrialFrames:
    def __init__(self):
        self.db=sqlite3.connect((PRIVATE/'B.db').as_uri()+'?mode=ro',uri=True,timeout=.025)
        self.db.execute('pragma query_only=ON')
    def owner(self):
        # The trial supervisor is the sole source of B processes. Verify its live child holds this exact database.
        import subprocess
        args=['systemctl','--user','show','gate-five-feed45-comparison','-p','MainPID','--value']
        pid=int(subprocess.check_output(args,timeout=2))
        a.require(pid>0,'registered trial recorder supervisor unavailable')
        children=Path('/proc',str(pid),'task',str(pid),'children').read_text().split()
        matches=[int(c) for c in children if Path('/proc',c,'cmdline').read_bytes().split(b'\0')[:-1]==[os.fsencode(sys.executable),b'-IB',os.fsencode(HERE/'collect45.py'),b'B']]
        a.require(len(matches)==1,'ambiguous trial recorder identity')
        want=(PRIVATE/'B.db').stat()
        a.require(any(os.path.samestat(want,f.stat()) for f in Path('/proc',str(matches[0]),'fd').iterdir() if f.exists()),'trial recorder descriptor')
    def rows(self,first,last):
        out={}
        for t,cap,ep,raw in self.db.execute('select * from frame where t between ? and ? order by t',(first,last)):
            a.require(t*1000000<=cap<(t+100)*1000000 and cap<=time.time_ns(),'capture chronology')
            q=json.loads(raw) if raw else None
            if q:
                a.require(q['exchange_ms']<=q['receive_ms']<=t,'quote chronology')
                if t-q['exchange_ms']>2000:q=None
            out[t]=(('B',ep),q,0,0)
        return out
def main(corrected=False):
    os.umask(0o077)
    for i in range(3):
        guard();a.capacity()
        a.require(int(next(l.split()[1] for l in Path('/proc/meminfo').read_text().splitlines() if l.startswith('MemAvailable:')))>=5400*1024,'insufficient spare memory for extra scorer')
        if i<2:time.sleep(3)
    p=json.loads((PRIVATE/'window.json').read_bytes());start,end=p['start'],p['end'];orig=(start+59999)//60000*60000
    now=time.time_ns()//1000000;last=now//60000*60000
    if now-last>=50000:
        time.sleep((last+60150-now)/1000);guard();a.capacity()
        now=time.time_ns()//1000000;last=now//60000*60000
    a.require(start<now<(end-60000 if corrected else orig+30*60000) and now-last<55000,'insufficient genuine warmup or scheduling margin')
    if corrected:
        import subprocess
        a.require(subprocess.check_output(['systemctl','--user','show','gate-five-feed45-candidate-reader','-p','MainPID','--value'],text=True).strip()=='0','prior candidate still active')
    path=PRIVATE/('staged-corrected.db' if corrected else 'staged-shadow.db')
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
    reader=TrialFrames()
    try:
        reader.owner()
        with closing(sqlite3.connect(path)) as db:
            a.ledger(db)
            for t in range(max(orig,last-30*60000),last+1,60000):
                session,book=a.checkpoint_input(reader.rows(t-10000,t),t)
                a.put(db,dict(session=session or 'B',book=book,t=t,scope='cold-input-only' if corrected else 'warmup-input-only',outputs={n:{} for n in a.NAMES}))
            a.observe(reader,db,lambda:False,until=end,authorize=guard)
    finally:reader.db.close()
if __name__=='__main__':main(sys.argv[1:]==['--corrected'])
