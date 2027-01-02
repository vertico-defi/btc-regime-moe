"""Measure first visibility in a separate read-only SQLite connection. Never hold a read transaction between polls."""
from contextlib import closing
from pathlib import Path
import json,os,sqlite3,statistics,time
base=Path(__file__).resolve().parent
def run():
    path=base.parent/'operations_20270101/state/capture.sqlite3'
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=.05)) as db:
        db.execute('pragma query_only=ON')
        first=last=db.execute('select max(t) from frame').fetchone()[0]
        end=time.monotonic()+60;offsets=[];fresh=0;missed=0
        while time.monotonic()<end:
            rows=db.execute('select t,capture_ns,quote is not null from frame where t>? order by t limit 64',(last,)).fetchall()
            now=time.time_ns()
            for t,ns,book in rows:
                assert t>last and t*10**6<=ns<=(t+100)*10**6<=now+100*10**6
                missed+=(t-last)//100-1;offsets.append((now-ns)/1e6);fresh+=book;last=t
            time.sleep(.025)
    assert offsets
    return dict(first_exclusive=first,last=last,frames=len(offsets),missing_frames=missed,fresh=fresh,
                visibility_ms_median=statistics.median(offsets),visibility_ms_p99=sorted(offsets)[int(.99*(len(offsets)-1))],
                visibility_ms_max=max(offsets),visible_after_100ms=sum(x>=100 for x in offsets))
if __name__=='__main__':
    os.umask(0o077);v=run()
    with (base/('visibility-'+str(time.time_ns())+'.json')).open('x') as out:json.dump(v,out)
    print(v)
