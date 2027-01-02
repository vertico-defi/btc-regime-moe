"""Prospective ineligibility evidence for the fresh recorder generations after a guarded interruption."""
from contextlib import ExitStack,closing
from pathlib import Path
from types import SimpleNamespace
import json,os,sqlite3,sys,time
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from policies import Policy,AGES
from collect45 import PRIVATE,guard
def main():
    os.umask(0o077);guard();p=json.loads((PRIVATE/'window.json').read_bytes());end=p['end']
    with ExitStack() as stack:
        dbs={k:stack.enter_context(closing(sqlite3.connect((PRIVATE/(k+'3.db')).as_uri()+'?mode=ro',uri=True,timeout=.005))) for k in 'BCD'}
        starts={k:d.execute('select min(t) from frame').fetchone()[0] for k,d in dbs.items()}
        assert all(t is not None and 0<end-t<1800000 for t in starts.values())
        # No model weights are required while fewer than 31 endpoints can exist.
        engines={k:{n:Policy(n,SimpleNamespace(hmm=SimpleNamespace(q=None,t=None))) for n in AGES} for k in dbs}
        out=stack.enter_context((PRIVATE/'forecast-cold.jsonl').open('x'));t=(time.time_ns()//60000000000+1)*60000
        while t<end:
            while time.time_ns()<t*10**6:
                time.sleep(min(.25,max(0,t/1000-time.time())))
            for k,db in dbs.items():
                row=db.execute('select captured,q from frame where t=?',(t,)).fetchone()
                while not row and time.time_ns()<(t+60)*10**6:
                    time.sleep(.002);row=db.execute('select captured,q from frame where t=?',(t,)).fetchone()
                cap,raw=row or (None,None);q=json.loads(raw) if raw else None
                r=dict(source=k,t=t,strict=False,session=k+'3',cap=cap,book_ref=[q['id'],q['exchange_ms'],q['receive_ms']] if q else None,
                       execution_source_ok=bool(q and t-q['exchange_ms']<=2000),outputs={})
                for n,model in engines[k].items():
                    before=time.time_ns();v=model.step(k+'3',t,q,False);v.update(began_ns=before,finish_ns=time.time_ns())
                    assert not v['predictions'];r['outputs'][n]=v
                out.write(json.dumps(r)+'\n');out.flush()
            guard();t+=60000
if __name__=='__main__':main()
