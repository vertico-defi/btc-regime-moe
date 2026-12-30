"""Attribute missing decision windows from a CLOSED observation snapshot."""
from collections import Counter
import datetime as dt
import json
from pathlib import Path
import sqlite3
import sys


def millis(iso):
    return int(dt.datetime.fromisoformat(iso).timestamp()*1000)


def assess(path, incident):
    info=json.loads(incident.read_bytes())
    lower, upper=map(millis,info['window'])
    invalid=[(lower-1800000,lower-100,'initial')]
    sessions=info['sessions']
    gaps=[]
    drains=[(millis(row['time']),row) for row in info['drains']]
    def reason(row):
        if row['reason']=="['swap_activity']":
            if (0<row['delta'][0]<=8 and row['delta'][1]==0 and row['worker_alerts']==['swap_activity']
                    and row['mem_GiB']>=4 and max(row['memory_psi'][0]/5,row['memory_psi'][1],
                    row['io_psi'][0]/20,row['io_psi'][1]/5)<1):
                return 'matched swap'
            return 'unmatched swap'
        return 'I/O' if 'io_pressure' in row['reason'] else 'heartbeat'
    if any(path.with_name(path.name+x).exists() for x in ('-wal','-shm','-journal')):
        raise ValueError('only an isolated closed snapshot may be used')
    db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    prior='initial'
    for i,session in enumerate(sessions):
        first,end=session['first_slot'],session['final_checkpoint']
        prev=first-100
        seen=False
        for t,valid in db.execute('select t,bid is not null and ask is not null from ticks where t between ? and ? order by t',(first,end)):
            if t!=prev+100:
                gaps.append([prev,t,(t-prev)//100-1])
                invalid.append((prev+100,t-100,'within-session slot'))
            if not valid:
                invalid.append((t,t,'within-session null' if seen else prior))
            else:seen=True
            prev=t
        at,row=min(drains,key=lambda r:abs(r[0]-session['ended_ms']))
        if abs(at-session['ended_ms'])>4000:
            raise ValueError('unmatched end of session')
        prior=reason(row)
        until=sessions[i+1]['first_slot']-100 if i+1<len(sessions) else upper
        invalid.append((end+100,until,prior))
    actual={x for x, in db.execute('select t from decisions where t between ? and ?',(lower,upper))}
    db.close()
    combos=Counter()
    possibilities={'bounded swap':{'matched swap'},'slot capture':{'within-session slot'},
                   'both':{'matched swap','within-session slot'}}
    ceilings=Counter()
    for t in range((lower+59999)//60000*60000,upper+1,60000):
        conflicts={why for start,end,why in invalid if start<=t and t-1800000<=end}
        if (not conflicts)!=(t in actual):
            raise ValueError('causal window disagrees with committed decisions')
        if conflicts:
            combos[' + '.join(sorted(conflicts))]+=1
            for key,allowed in possibilities.items():
                if conflicts<=allowed:ceilings[key]+=1
    return dict(observed=combos,conditional_upper_minutes=ceilings,in_session_gaps=gaps)


if __name__=='__main__':
    print(json.dumps(assess(*(Path(s) for s in sys.argv[1:])),indent=2))
