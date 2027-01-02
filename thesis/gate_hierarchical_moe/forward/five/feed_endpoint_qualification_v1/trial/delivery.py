"""Private first-visibility evidence for conservative modeled execution. No journal writes."""
from contextlib import ExitStack,closing
import gzip,json,os,sqlite3,struct,sys,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from collect45 import PRIVATE,guard,now
FORMAT=struct.Struct('<cqqq')
def main():
    end=json.loads((PRIVATE/'window.json').read_bytes())['end']
    with ExitStack() as stack:
        out=stack.enter_context(gzip.open(PRIVATE/'delivery.bin.gz','xb',compresslevel=1))
        dbs={}
        for k in 'ABCD':
            p=PRIVATE.parent.parent/'operations_20270101/state/capture.sqlite3' if k=='A' else PRIVATE/(('D2' if k=='D' else k)+'.db')
            dbs[k]=stack.enter_context(closing(sqlite3.connect(p.as_uri()+'?mode=ro',uri=True,timeout=.003)))
        cursor={k:now()//100*100 for k in dbs};last_guard=0
        while now()<end+100:
            for k,db in dbs.items():
                col='capture_ns' if k=='A' else 'captured'
                try:rows=db.execute('select t,'+col+' from frame where t>? and t<? order by t limit 32',(cursor[k],end)).fetchall()
                except sqlite3.OperationalError as e:
                    if 'locked' not in str(e):raise
                    continue
                stamp=time.time_ns()
                for t,c in rows:
                    if c>stamp:raise ValueError('future evidence')
                    out.write(FORMAT.pack(k.encode(),t,c,stamp));cursor[k]=t
            if now()-last_guard>5000:guard();out.flush();last_guard=now()
            time.sleep(.025)
if __name__=='__main__':os.umask(0o077);main()
