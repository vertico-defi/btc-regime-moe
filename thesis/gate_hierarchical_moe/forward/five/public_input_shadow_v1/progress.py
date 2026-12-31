"""One read-only progress sample for the approved shadow workspace."""
import json,shutil,sqlite3,sys,time
from pathlib import Path
from contextlib import closing
def progress(work):
    scope=work/'private/shadow-public'
    meta=json.loads((scope/'run.json').read_bytes());start=meta['start']
    path=scope/'fixture/tmp/synthetic/shadow/paper.sqlite3'
    uri=path.resolve().as_uri()+'?mode=ro'
    if not path.with_name(path.name+'-wal').exists():uri+='&immutable=1'
    with closing(sqlite3.connect(uri,uri=True,timeout=.25)) as db:
        db.execute('pragma query_only=ON');db.execute('begin')
        first,slot,done=db.execute('select min(t),max(t),count(*) from captures').fetchone()
        ex=db.execute('select exchange_ms from ticks where t=?',(slot,)).fetchone()
        dec,last=db.execute('select count(*),max(t) from decisions').fetchone()
    now=time.time_ns()//1000000
    return dict(observed_slot=slot,slot_age_ms=now-slot if slot else None,quote_age_ms=now-ex[0] if ex and ex[0] else None,
                committed=done,planned=meta['count'],joint_batches=dec,last_decision_ms=last,
                scheduled_end_utc=time.strftime('%H:%M:%S',time.gmtime((start+7200000)/1000)),
                filesystem_free_bytes=shutil.disk_usage(work).free)
if __name__=='__main__':print(json.dumps(progress(Path(sys.argv[1]).resolve())))
