"""Summarize actual position paths without saving full ledgers."""
from pathlib import Path
import json,sys
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent;B=P.parent/'gate_hierarchical_moe_phase1b_20261219';R=P/'results';entries={};summary=[];count=0
for fold in (1,2,3):
 for seed in (42,43,44):
  for budget in (50,300):
   p=B/f'runs/fold{fold}_seed{seed}/budget{budget}';shared=np.load(p/'shared_predictions.npz');times=shared['timestamp'];trend=shared['trend']
   for arch in ('affine','nonlinear'):
    for variant in ('real','neutral'):
     arm=arch+'_'+variant
     for mode in ('raw','calibrated'):
      r=json.loads((p/f'{arm}_{mode}_replay.json').read_text());ev=[x for x in r['events'] if x[1]=='entry'];et=np.array([e[0]*100-100 for e in ev],dtype=np.int64);ix=np.searchsorted(times,et);assert (ix<len(times)).all() and np.array_equal(times[ix],et);side=np.array([x[2] for x in ev]);sgn=np.sign(trend[ix]-.5);entries[(fold,seed,budget,arch,variant,mode)]={e[0]:e[2] for e in ev};occ=r['occupancy_slots'];total=sum(occ.values());summary.append(dict(fold=fold,seed=seed,budget=budget,architecture=arch,variant=variant,replay=mode,entries=len(ev),trend_same=int((side*sgn>0).sum()),trend_opposite=int((side*sgn<0).sum()),trend_neutral=int((sgn==0).sum()),long_pct=100*occ.get('1',0)/total,flat_pct=100*occ.get('0',0)/total,short_pct=100*occ.get('-1',0)/total,turnover=r['turnover']));count+=1
   print('BEHAVIOR',fold,seed,budget,flush=True)
pairs=[]
for fold in (1,2,3):
 for seed in (42,43,44):
  for budget in (50,300):
   for arch in ('affine','nonlinear'):
    for mode in ('raw','calibrated'):
     a=entries[(fold,seed,budget,arch,'real',mode)];b=entries[(fold,seed,budget,arch,'neutral',mode)];same=a.keys()&b.keys();pairs.append(dict(fold=fold,seed=seed,budget=budget,architecture=arch,replay=mode,real_entries=len(a),neutral_entries=len(b),same_timestamp=len(same),same_side=sum(a[t]==b[t] for t in same),opposite_side=sum(a[t]!=b[t] for t in same),real_only=len(a.keys()-b.keys()),neutral_only=len(b.keys()-a.keys())))
assert count==144;pd.DataFrame(summary).to_csv(R/'entry_trend_occupancy.csv',index=False);pd.DataFrame(pairs).to_csv(R/'realized_entry_overlap.csv',index=False);print('BEHAVIOR_COMPLETE',count,flush=True)
