"""Bounded read-only queries through the established journal observer and generation checks."""
import json
from pathlib import Path
import sqlite3
import sys
import time

def inspect(project,base):
    sys.path.insert(0,str(base/'dashboard'))
    import vqr_five as obs
    path,identity=obs._locate_journal(project/'experiments/gate_moe_forward_five/production')
    db=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=.2,isolation_level=None)
    try:
        db.execute('pragma query_only=ON');db.execute('pragma trusted_schema=OFF');db.execute('begin')
        obs._verify_generation(db.execute("select v from meta where k='signature'").fetchone()[0],identity[0])
        last=db.execute('select max(t) from ticks').fetchone()[0]
        def batch(pair):
            t,b=pair;v=obs._action(t,b,last)
            return dict(t=t,joint=set(v['predictions'])==set(obs.ROSTER),delay=v['finished_ms']-t,risk=v['risk_allowed'],on_time=v['on_time'])
        def timely(row):return row['joint'] and 0<=row['delay']<100
        def trios(rows):
            return [rows[k-2:k+1] for k in range(2,len(rows)) if all(timely(x) for x in rows[k-2:k+1]) and
                    rows[k-2]['t']+60000==rows[k-1]['t']==rows[k]['t']-60000]
        event=1798673223000    # original timer requested start at 23:27:03 UTC
        rows=db.execute('select previous_checkpoint,first_slot,final_checkpoint from sessions where first_slot between ? and ? limit 2',(event,event+120000)).fetchall()
        assert len(rows)==1
        previous,first,end=rows[0];assert end-first<3600000
        data={t:ok for t,ok in db.execute('select t,book_id is not null from ticks where t between ? and ? order by t limit 36001',(first,end))}
        batches=[batch(p) for p in db.execute('select t,payload from decisions where t between ? and ? order by t limit 61',(first,end))]
        by_t={v['t']:v for v in batches};t0=((first+59999)//60000)*60000
        cats=dict(initial_warm=0,subsequent_gaps_or_invalid=0,eligible_timely=0,eligible_late=0)
        streak=0
        for t in range(first,end+1,100):
            streak=streak+1 if data.get(t) else 0
            if t%60000:continue
            if t in by_t:
                assert streak>=18001 and by_t[t]['joint']
                cats['eligible_timely' if timely(by_t[t]) else 'eligible_late']+=1
            elif t-first<1800000:cats['initial_warm']+=1
            else:
                assert streak<18001
                cats['subsequent_gaps_or_invalid']+=1
        latest=[batch(p) for p in reversed(db.execute('select t,payload from decisions order by t desc limit 120').fetchall())]
        historical_trios=trios(batches);latest_trios=trios(latest)
        result=dict(historical=dict(start_request=event,last_before_stop=previous,first_slot=first,end=end,
                    first_batch=batches[0] if batches else None,first_three=historical_trios[0] if historical_trios else [],
                    missed_slots=(end-first)//100+1-len(data),invalid_quotes=sum(not ok for ok in data.values()),categories=cats,
                    risk_vetoed=sum(not x['risk'] for x in batches),guard_gap_boundaries=len(range((previous//60000+1)*60000,first,60000))),
                    latest=latest[-1],latest_three=latest_trios[-1] if latest_trios else [],sample_ms=int(time.time()*1000))
        assert obs._locate_journal(project/'experiments/gate_moe_forward_five/production')[1]==identity
        return result
    finally:db.close()
if __name__=='__main__':print(json.dumps(inspect(*(Path(x).resolve() for x in sys.argv[1:])),indent=2))
