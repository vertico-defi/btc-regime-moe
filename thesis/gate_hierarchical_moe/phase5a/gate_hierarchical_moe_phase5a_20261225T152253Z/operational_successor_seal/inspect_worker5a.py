"""Read-only inspection of locked, pre-2026 historical decisions."""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
import numpy as np
import annual_lock5a
import core5a
import diagnostics5a
import hmmfit5a
from keys5a import Key
from worker5a import Context


def utc_ms(text):
    t=datetime.fromisoformat(text.replace('Z','+00:00'))
    if t.tzinfo is None or t.utcoffset().total_seconds()!=0:raise ValueError('timestamp must explicitly specify UTC')
    return int(t.timestamp()*1000)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fold',type=int,choices=(1,2,3),required=True)
    p.add_argument('--bank-seed',type=int,choices=(42,43,44),required=True)
    p.add_argument('--gate-seed',type=int,choices=(42,43,44),required=True)
    p.add_argument('--condition',choices=('X1','X1H'),required=True)
    p.add_argument('--arm',choices=('A','N'),required=True)
    p.add_argument('--event',choices=('entry','abstention','blocked','all'),default='entry')
    p.add_argument('--last',type=int,default=10)
    p.add_argument('--timestamp',help='exact UTC decision timestamp, for example 2025-01-01T00:00:00Z')
    a=p.parse_args()
    if not 1<=a.last<=100:raise ValueError('--last must be between 1 and 100')
    chosen=Key(a.fold,a.bank_seed,a.gate_seed,a.condition,a.arm)
    ctx=Context();core=core5a.Core(ROOT,ctx.guard);design=core.design()
    lock=annual_lock5a.verify(ROOT,design,ctx.guard)
    records={r['key']:r for r in json.loads((ROOT/annual_lock5a.REL).read_text())['records']}
    E=core.parent.evaluation(core.prior_key(a.fold,a.bank_seed,a.bank_seed,'X1',a.arm))
    reader=diagnostics5a.Diagnostics(core)
    inputs={c:reader._inputs(Key(a.fold,a.bank_seed,a.gate_seed,c,a.arm),E,records) for c in ('X1','X1H')}
    qhash,qt,q=core.posterior(a.fold)
    filtered=ROOT/'hmm'/f'fold{a.fold}'/'filtered.npz'
    with np.load(filtered,allow_pickle=False) as z: reset=z['reset'].copy()
    er=json.loads((ROOT/'receipts/hmm_clock_join.json').read_text());ep=ROOT/'data/hmm_emissions.npz'
    if hmmfit5a.sha(ep)!=er['output_sha256']:raise ValueError('emission source changed')
    with np.load(ep,allow_pickle=False) as z:et=z['timestamp'].copy();em=z['raw'].copy()
    account=inputs[a.condition][2]; n=len(E.t)
    if a.timestamp:
        ts=utc_ms(a.timestamp)
        if ts>=1767225600000:raise ValueError('reserved 2026 timestamp is forbidden')
        i=int(np.searchsorted(E.t,ts))
        if i>=n or int(E.t[i])!=ts:raise ValueError('timestamp is not on the authenticated fold clock')
        indices=np.array([i],dtype=np.int64)
    else:
        if a.event=='entry': mask=np.zeros(n,dtype=bool);mask[account['trades']['index']]=True
        elif a.event=='abstention':mask=(account['scheduled'] & (account['calls']==0))
        elif a.event=='blocked':mask=(account['calls']!=0)&~account['available']
        else:mask=np.ones(n,dtype=bool)
        indices=np.flatnonzero(mask)[-a.last:]
    trades={int(row['index']):row for row in account['trades']}
    rows=[]
    for i in indices:
        i=int(i);t=int(E.t[i]);ei=int(np.searchsorted(et,t));qi=int(np.searchsorted(qt,t))
        if ei>=len(et) or qi>=len(qt) or int(et[ei])!=t or int(qt[qi])!=t:raise ValueError('missing exact emission/posterior join')
        experts=E.P[i]; lo=float(experts.min());hi=float(experts.max());b=float(E.b[i]);screen=b>=.2 and bool(account['scheduled'][i])
        reachable=[]
        if screen and lo<=.45:reachable.append('short')
        if not screen or (hi>.45 and lo<.55):reachable.append('abstain')
        if screen and hi>=.55:reachable.append('long')
        variants={}
        for condition,(w,pred,_) in inputs.items():
            x=float(pred[i]);variants[condition]={'weights':[float(v) for v in w[i]],'direction_probability':x,
                'joint_mass':{'upper':b*x,'lower':b*(1-x),'neither':1-b}}
        tr=trades.get(i)
        trade=None if tr is None else {'entry_utc':datetime.fromtimestamp(int(tr['entry'])/1000,timezone.utc).isoformat(),
             'exit_utc':datetime.fromtimestamp(int(tr['exit'])/1000,timezone.utc).isoformat(),
             'side':int(tr['side']),'exit_reason':str(tr['reason']),'gross_return':float(tr['ret'])}
        rows.append({'utc':datetime.fromtimestamp(t/1000,timezone.utc).isoformat(),
            'emissions':{'log_volatility':float(em[ei,0]),'signed_displacement_10m':float(em[ei,1])},
            'reset':bool(reset[qi]),'state_posterior':[float(v) for v in q[qi]],
            'expert_probabilities':[float(v) for v in experts],'breakout_probability':b,
            'matched_gates':variants,'accessible_actions':reachable,
            'account_state':{'available':bool(account['available'][i]),'position':int(account['position'][i]),
               'pending':int(account['pending'][i]),'scheduled':bool(account['scheduled'][i])},
            'submitted_action':int(account['calls'][i]) if account['orders'][i] else None,
            'decision_call':int(account['calls'][i]),'fill':trade})
    print(json.dumps({'scope':'private historical decisions; 2023–2025 only','key':chosen.name,
          'design_sha256':design,'annual_lock_sha256':lock['sha256'],'posterior_commit_sha256':qhash,
          'event':a.event,'rows':rows},sort_keys=True,allow_nan=False,indent=2))


if __name__=='__main__':main()
