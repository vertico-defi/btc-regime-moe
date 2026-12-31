"""Reporting only, over the private saved extracts. No service access or trial execution."""
from collections import Counter,defaultdict
from itertools import groupby
import json
from pathlib import Path
import sys

def summarize(private):
    read=lambda name:json.loads((private/name).read_bytes())
    minutes=[json.loads(line) for line in (private/'minutes.jsonl').read_text().splitlines()]
    incidents=read('incidents.json')
    logs=[json.loads(line) for line in (private/'units.jsonl').read_text().splitlines()]
    chains=defaultdict(Counter)
    count=Counter()
    for valid,group in groupby(minutes,key=lambda row:row.get('timely',False)):
        values=list(group)
        if valid:continue
        row=values[0]
        owners=[i for i in incidents if i['last']<row['t']<=i['end']]
        reason=('within-session discontinuity' if row['category']=='broken_observation_window' else
                owners[0]['reason'] if len(owners)==1 else 'unknown')
        count[reason]+=1
        chains[reason].update(r['category'] for r in values)
    windows=defaultdict(dict)
    for r in logs:
        m=r['MESSAGE']
        if r.get('_SYSTEMD_USER_UNIT')!='gate-five-recovery.service' or not m.startswith('Five recovery ['):continue
        invocation=m.split(']')[0].split('[')[1]
        utc=int(r['__REALTIME_TIMESTAMP'])//1000
        if m.endswith('checking 120 seconds of quiet guards'):windows[invocation]['start']=utc
        if m.endswith('requested normal start of enrolled cohort'):windows[invocation]['end']=utc
    quiet=sum(any('start' in w and 'end' in w and w['start']<=r['t']<w['end'] for w in windows.values())
              for r in minutes if r['category']=='between_sessions')
    assert sum(sum(c.values()) for c in chains.values())==1145
    return dict(episodes=count,stages=chains,minutes_in_observed_quiet_check=quiet)

if __name__=='__main__':print(json.dumps(summarize(Path(sys.argv[1])),indent=2))
