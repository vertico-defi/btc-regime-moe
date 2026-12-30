"""Paired, elapsed-minute recovery diagnostics from separately reconciled arms."""
from pathlib import Path
import json
import sqlite3
import sys
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import arm
from reconcile import db_read,paired,same,summarize


def minute_summary(indices,a,d):
    result={'scheduled':0,'both_timely':0,'only_A_timely':0,'only_D_timely':0,'neither_timely':0}
    for i in indices:
        def timely(rows):
            if i not in rows:return False
            action=rows[i][0]
            return 0<=action['finished_ms']-action['timestamp_ms']<100
        x,y=timely(a),timely(d)
        key=('both_timely' if y else 'only_A_timely') if x else ('only_D_timely' if y else 'neither_timely')
        result[key]+=1
        result['scheduled']+=1
    return result


def compare(root,models,count=None,pauses=None):
    count=arm.COUNT if count is None else count
    pauses=arm.STALL if pauses is None else pauses
    result={}
    batches={}
    for name in arm.CFG['arms']:
        f=root/name
        if not (f/'outcome.json').exists():
            result[name]={'status':'no completed outcome','eligible':0,'timely':0};continue
        if not (f/'run.json').exists():
            result[name]={'status':'prestart interruption','eligible':0,'timely':0};continue
        result[name],batches[name]=summarize(f,models,count,pauses)
    if len(batches)!=2:
        result['assessment']='Insufficient paired evidence'
        return result
    a,d=batches['A'],batches['D']
    pairs=paired(a,d,models)
    common=sorted(a.keys()&d.keys())
    first_pause=min(pauses,default=count)
    origins=range(0,count,600)
    pairs['full']=minute_summary(origins,a,d)
    pairs['after_initial_warmup']=minute_summary(range(arm.CFG['warmup_slots']-1,count,600),a,d)
    pairs['clean_before_injection']=minute_summary((i for i in origins if i<=first_pause),a,d)
    pairs['unpaired']={'A':len(a.keys()-d.keys()),'D':len(d.keys()-a.keys())}
    def diagnose(i):
        def prior(rows):
            prev=rows.get(i-600)
            return models.hmm.pi if prev is None else np.asarray(prev[0]['state'])@models.hmm.transition
        aa,fa=a[i];dd,fd=d[i]
        inputs=same({k:v for k,v in fa.items() if k!='timestamp_ms'},{k:v for k,v in fd.items() if k!='timestamp_ms'})
        return dict(minute=i//600,same_inputs=inputs,prior_linf=float(np.max(np.abs(prior(a)-prior(d)))),
                    posterior_linf=float(np.max(np.abs(np.asarray(aa['state'])-dd['state']))),
                    reg_abs=abs(aa['predictions']['REG']['direction']-dd['predictions']['REG']['direction']),
                    reg_call_disagrees=aa['predictions']['REG']['call']!=dd['predictions']['REG']['call'])
    resets=result['A']['reset_indices']
    windows=[]
    for j,reset in enumerate(resets):
        end=resets[j+1] if j+1<len(resets) else count
        matched=[i for i in common if reset<=i<end]
        consecutive=max((sum(1 for _ in g) for _,g in __import__('itertools').groupby(enumerate(matched),lambda p:p[1]-p[0]*600)),default=0)
        rows=[diagnose(i) for i in matched]
        windows.append(dict(reset_seq=reset,common_minutes=len(matched),max_consecutive=consecutive,
            first_three=rows[:3],max_prior_linf=max((x['prior_linf'] for x in rows),default=None),
            max_posterior_linf=max((x['posterior_linf'] for x in rows),default=None),
            max_reg_abs=max((x['reg_abs'] for x in rows),default=None),
            reg_call_disagreements=sum(x['reg_call_disagrees'] for x in rows)))
    pairs['recovery_windows']=windows
    final=[i for i in common if resets and i>=resets[-1]]
    pairs['after_joint_recovery']=minute_summary((i for i in origins if final and i>=final[0]),a,d)
    # Compare observable L1 identity at equal elapsed indices, ignoring UTC epoch.
    def inputs(name):
        db=db_read(root/name/'fixture/tmp/synthetic'/name/'paper.sqlite3')
        try:return {i:(uid,b,bs,ask,az) for i,uid,b,bs,ask,az in db.execute('select seq,book_id,bid,bid_size,ask,ask_size from ticks join captures using(t)')}
        finally:db.close()
    qa,qd=inputs('A'),inputs('D')
    intersect=qa.keys()&qd.keys()
    pairs['observed_books']={'common':len(intersect),'different':sum(qa[i]!=qd[i] for i in intersect),'only_A':len(qa.keys()-qd.keys()),'only_D':len(qd.keys()-qa.keys())}
    result['paired']=pairs
    checks={'complete':all(result[n]['status']=='complete' for n in batches),
            'all_challenges':all(not result[n]['missing_injections'] for n in batches),
            'positive_gain':result['D']['timely']>result['A']['timely'],
            'candidate_captures_every_slot':result['D']['valid_slots']==count and not result['D']['source_unreceived'],
            'no_overflow':result['D']['overflow']==0,'recovery_common':bool(windows and windows[-1]['max_consecutive']>=3),
            'replay_and_durability':all(result[n]['checkpoint_reconciled'] and result[n]['clean_close'] for n in batches)}
    result['criteria']=checks
    result['assessment']='Advance to planning a read-only live-input shadow' if all(checks.values()) else 'Withhold promotion'
    return result

if __name__=='__main__':
    project,folder=[Path(k).resolve() for k in sys.argv[1:]]
    print(json.dumps(compare(folder,arm.bind(project).load()),indent=2,allow_nan=False))
