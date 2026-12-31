"""Reconcile a fixed historical interval from authenticated committed metadata and systemd logs."""
import ast
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

HERE=Path(__file__).resolve().parent
PRIVATE=HERE/'private'
END=int(datetime(2026,12,31,6,15,tzinfo=timezone.utc).timestamp()*1000)
START=END-86400000
UNIT='gate-five-local.service'
PREFIX='RuntimeError: supervisor requested a guarded drain: '

def rows(path):
    with path.open() as stream:return [json.loads(line) for line in stream]

def classify(msg):
    if msg.startswith(PREFIX):
        alerts=ast.literal_eval(msg[len(PREFIX):])
        return {'swap_activity':'swap','io_pressure':'IO pressure','memory_pressure':'memory pressure'}.get(
            alerts[0] if len(alerts)==1 else None,'mixed / lifecycle')
    return 'bounded worker / ambiguous' if msg=='RuntimeError: guard channel failed after clean accounting drain' else 'unknown'

def analyze(base):
    old=base/'availability_guard_20261231'
    sys.path[:0]=[str(old),str(base/'dashboard')]
    import availability, vqr_five as obs, attribution
    project=base.parents[1]
    prod=project/'experiments/gate_moe_forward_five/production'
    path,identity=obs._locate_journal(prod)
    ledger=PRIVATE/'minutes.jsonl'
    summary=availability.census(project,base,END,ledger,lambda:None) if not ledger.exists() else None
    minutes=rows(ledger)
    assert [r['t'] for r in minutes]==list(range(START,END,60000))
    events=rows(PRIVATE/'units.jsonl')
    # Historical range must have bracketing log rows and a single authenticated boot.
    utc=lambda r:int(r['__REALTIME_TIMESTAMP'])//1000
    assert min(map(utc,events))<START and max(map(utc,events))>END
    assert {r['_BOOT_ID'] for r in events}=={Path('/proc/sys/kernel/random/boot_id').read_text().strip().replace('-','')}
    assert len({r['__CURSOR'] for r in events})==len(events)
    assert not any('Suppressed ' in r['MESSAGE'] or 'Missed ' in r['MESSAGE'] for r in events)
    byinv=defaultdict(list); manager=defaultdict(list); raw=Counter()
    for r in events:
        if r.get('_SYSTEMD_USER_UNIT')==UNIT:
            byinv[r['_SYSTEMD_INVOCATION_ID']].append(r)
            if START<=utc(r)<END and (r['MESSAGE'].startswith(PREFIX) or r['MESSAGE']=='RuntimeError: guard channel failed after clean accounting drain'):
                raw[classify(r['MESSAGE'])]+=1
        if r.get('_COMM')=='systemd' and r.get('USER_UNIT')==UNIT and r.get('USER_INVOCATION_ID'):
            manager[r['USER_INVOCATION_ID']].append(r)
    functions=rows(path.parent/'process_events.jsonl')
    with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as db:
        db.execute('pragma query_only=ON')
        obs._verify_generation(db.execute("select v from meta where k='signature'").fetchone()[0],identity[0])
        sessions=db.execute("select id,first_slot,final_checkpoint from sessions where first_slot is not null and first_slot<? and final_checkpoint>? order by first_slot",(END+7200000,START-10800000)).fetchall()
        def first_batches(left,right):
            values=[]
            for t,raw_batch in db.execute('select t,payload from decisions where t between ? and ? order by t',(left,right)):
                a=obs._action(t,raw_batch,right)
                if set(a['predictions'])==set(obs.ROSTER) and 0<=a['finished_ms']-t<100:
                    values.append((t,a['risk_allowed']))
            return values
        incidents=[]
        for (sid,first,last),(next_sid,restart,next_end) in zip(sessions,sessions[1:]):
            if last>=END or restart<START-1800000:continue
            ev=[e for e in functions if e.get('session_id')==sid]
            starts=[e for e in ev if e['event']=='start'];ends=[e for e in ev if e['event']=='loop_exit']
            inv=None;reason='unknown';qualified=False
            if len(starts)==len(ends)==1 and (starts[0]['pid'],starts[0]['start_ticks'])==(ends[0]['pid'],ends[0]['start_ticks']):
                pid=starts[0]['pid']
                hits=[(i,r) for i,rs in byinv.items() for r in rs if r.get('_PID')==str(pid) and r['MESSAGE'].startswith('{') and json.loads(r['MESSAGE']).get('last_timestamp_ms')==last]
                if not hits: # The bounded worker raises after drain instead of printing clean-drain JSON.
                    hits=[(i,r) for i,rs in byinv.items() for r in rs if r.get('_PID')==str(pid) and r['MESSAGE']=='RuntimeError: guard channel failed after clean accounting drain' and abs(utc(r)-last)<5000 and abs(ends[0]['utc_ms']-last)<5000]
                if len(hits)==1:
                    inv,child=hits[0]
                    reasons=[r for r in byinv[inv] if r['MESSAGE'].startswith(PREFIX) or r['MESSAGE']=='RuntimeError: guard channel failed after clean accounting drain']
                    if len(reasons)==1 and manager[inv]:
                        reason=classify(reasons[0]['MESSAGE']);qualified=True
            batches=first_batches(restart,next_end)
            incidents.append(dict(last=last,first=restart,end=next_end,session=sid,successor=next_sid,invocation=inv,
                reason=reason,linked=qualified,first_timely=next((t for t,r in batches),None),
                first_permitted=next((t for t,r in batches if r),None),timely=len(batches),risk_vetoed=sum(not r for t,r in batches)))
    assert obs._locate_journal(prod)[1]==identity
    totals=defaultdict(Counter);categories=Counter();assigned=Counter()
    for r in minutes:
        t=r['t'];category=r['category']
        if r.get('timely'):
            assert not r['omitted_in_window'] and not r['invalid_in_window']
            categories['timely permitted' if r['risk_allowed'] else 'timely risk veto']+=1
            continue
        categories[category]+=1
        owners=[(i,x) for i,x in enumerate(incidents) if x['last']<t<x['first'] or x['first']<=t<=x['end'] and r['session_start']==x['first']]
        assert len(owners)<=1
        stage={'between_sessions':'unavailable','initial_session_warmup':'rewarm','broken_observation_window':'lookback'}.get(category,'other')
        if stage=='lookback':reason='within-session discontinuity'
        else:reason=owners[0][1]['reason'] if owners else 'unknown'
        totals[reason][stage]+=1
        if owners:
            idx,x=owners[0];assigned[idx]+=1
            x.setdefault('minutes',Counter())[stage]+=1
    control=next(x for x in incidents if x['last']==1798669320200)
    assert (control['first'],control['first_timely'],control['minutes'],control['timely'],control['risk_vetoed'])==(1798673228200,1798675080000,{'unavailable':65,'rewarm':30},11,3)
    counts=Counter(x['reason'] for x in incidents if x['linked'] and START<=x['last']<END)
    assert sum(categories.values())==1440 and sum(sum(v.values()) for v in totals.values())==1440-categories['timely permitted']-categories['timely risk veto']
    recovery=attribution.breakdown(minutes,events)
    (PRIVATE/'incidents.json').write_text(json.dumps(incidents,indent=2))
    def in_window(r):return START<=utc(r)<END
    notices=[(i,r) for i,rs in manager.items() for r in rs if in_window(r) and 'Start request repeated too quickly.' in r['MESSAGE']]
    output=dict(window_start=START,window_end=END,minutes=categories,raw=raw,linked=counts,loss_by_trigger=totals,
                window_starts=sum(r['MESSAGE'].startswith('Started ') and in_window(r) for rs in manager.values() for r in rs),
                notices=len(notices),notice_invocations=len(set(i for i,r in notices)),recovery_stages=recovery,
                positive_control={k:control[k] for k in ('timely','risk_vetoed','minutes')},summary=summary)
    print(json.dumps(output,indent=2))
if __name__=='__main__':analyze(Path(sys.argv[1]).resolve())
