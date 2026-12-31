"""Group consecutive missed slots across replacement attempts; emit private interruption boundaries."""
from collections import Counter,defaultdict
from contextlib import closing
from itertools import groupby
import json
from pathlib import Path
import sqlite3
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from census import PRIVATE,START,END,rows

def analyze(base):
    minutes=rows(PRIVATE/'minutes.jsonl')
    inc=json.loads((PRIVATE/'incidents.json').read_bytes())
    sys.path.insert(0,str(base/'dashboard'))
    import vqr_five as obs
    path,identity=obs._locate_journal(base.parents[1]/'experiments/gate_moe_forward_five/production')
    episodes=[];unavailable_grid=Counter()
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
        db.execute('pragma query_only=ON')
        obs._verify_generation(db.execute("select v from meta where k='signature'").fetchone()[0],identity[0])
        for r in minutes:
            if r.get('timely') or r['category']=='between_sessions':continue
            v=db.execute('select book_id is not null from ticks where t=?',(r['t'],)).fetchone()
            if v!=(1,):unavailable_grid[r['category']]+=1
        for timely,group in groupby(minutes,key=lambda r:r.get('timely',False)):
            data=list(group)
            if timely:continue
            a,b=data[0]['t'],data[-1]['t']
            c=[i for i in inc if i['last']<a and (a<i['first'] or i['first']<=a<=i['end'])]
            assert len(c)<=1
            q=data[0]['category']
            trigger=c[0]['reason'] if c and q in ('between_sessions','initial_session_warmup') else 'within-session discontinuity' if q=='broken_observation_window' else 'unknown'
            first=next((i for i in inc if i['last']>=a and i['last']<=b),None)
            follow=[i for i in inc if a<=i['last']<b+60000]
            before=db.execute('select max(t) from ticks where t<?',(a,)).fetchone()[0]
            # For within-session lookback loss there is no disconnected writer to restore.
            sessions=[i for i in inc if a-60000<=i['last']<b+60000]
            recovered=None;permitted=None
            for t,raw in db.execute('select t,payload from decisions where t>? and t<=? order by t',(b,END+7200000)):
                action=obs._action(t,raw,END+7200000)
                if set(action['predictions'])==set(obs.ROSTER) and 0<=action['finished_ms']-t<100:
                    if recovered is None:recovered=t
                    if action['risk_allowed']:permitted=t;break
            episodes.append(dict(first_minute=a,last_minute=b,primary=trigger,stages=dict(Counter(r['category'] for r in data)),
                                 last_slot_before_boundary=before,writer_changes=[{k:i[k] for k in ('last','first','reason','first_timely','first_permitted')} for i in sessions],
                                 subsequent_stops=len(follow),next_timely=recovered,next_permitted=permitted))
    assert obs._locate_journal(base.parents[1]/'experiments/gate_moe_forward_five/production')[1]==identity
    totals=defaultdict(Counter)
    for e in episodes:totals[e['primary']].update(e['stages'])
    assert sum(sum(x.values()) for x in totals.values())==1145
    (PRIVATE/'episodes.json').write_text(json.dumps(episodes,indent=2))
    return dict(episodes=Counter(e['primary'] for e in episodes),by_initiating_stage=totals,missing_grid_at_in_session_boundary=unavailable_grid)
if __name__=='__main__':print(json.dumps(analyze(Path(sys.argv[1]).resolve()),indent=2))
