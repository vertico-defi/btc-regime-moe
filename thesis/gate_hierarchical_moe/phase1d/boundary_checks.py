"""Independent boundary-label and actual-feature prefix checks on A periods."""
from pathlib import Path
import sys,json,numpy as np,pandas as pd
P=Path(__file__).resolve().parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';C=ROOT/'experiments/gate_hierarchical_moe_phase1c_20261219T170338Z';sys.path.insert(0,str(A));from features import feature_chunk;from decimal_midpoint import DecimalMidpoint
BASE=1625097600000;start=1640995200000;end=1722470400000;skip=(start-BASE)//60000;n=(end-start)//60000;d=pd.read_csv(A/'data/phase0_corrected.csv',skiprows=range(1,int(skip)+1),nrows=int(n));v=pd.read_csv(A/'data/features.csv',skiprows=range(1,int(skip)+1),nrows=int(n));t=d.decision_utc_ms.to_numpy('int64');grid=np.memmap(ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64');s=json.loads((C/'SPLITS.json').read_text());thresholds=json.loads((C/'GROUP_THRESHOLDS.json').read_text());source=DecimalMidpoint();rows=[]
for fold in s:
 a,w,c,e=fold['milliseconds'];med=thresholds[str(fold['fold'])]
 for name,lo,hi in [('F',a,w),('W',w,c),('V',c,e)]:
  eligible=d.eligible_at_t.to_numpy(bool);ix=np.flatnonzero(eligible&(t>=lo)&(t+600200<hi));assert len(ix)>0
  for ii in sorted(set([ix[0],ix[-1]])):
   slot=int((t[ii]-BASE)//100);local=np.asarray(grid[slot-18000:slot+601]).copy();a0=feature_chunk(local,np.array([18000]),np.array([True]))[0];changed=local.copy();changed[18001:]=np.nan;a1=feature_chunk(changed,np.array([18000]),np.array([True]))[0];np.testing.assert_array_equal(a0,a1);assert abs(a0[1]-v.trend.iloc[ii])<1e-10 and abs(a0[2]-v.z.iloc[ii])<1e-9;vol=np.diff(np.log(local[np.arange(0,18001,600)])).std(ddof=0);group=(np.sign(a0[1]*a0[2]),vol<=med);vol2=np.diff(np.log(changed[np.arange(0,18001,600)])).std(ddof=0);assert group==(np.sign(a1[1]*a1[2]),vol2<=med)
   anchor=grid[slot+1];observed=-1;trigger=-1
   if np.isfinite(anchor) and anchor>0:
    observed=0
    for j in range(2,6002):
     p=grid[slot+j]
     if not np.isfinite(p) or p<=0:observed=-1;break
     up=200*p-201*anchor;down=200*p-199*anchor;tol=400*np.finfo(float).eps*max(p,anchor)
     if abs(up)<=tol or abs(down)<=tol:
      x=source.direction(int(t[ii]+100),int(t[ii]+j*100));up=1 if x==1 else -1;down=-1 if x==-1 else 1
     if up>=0:observed=1;trigger=int(t[ii]+j*100);break
     if down<=0:observed=2;trigger=int(t[ii]+j*100);break
   assert observed==d.outcome.iloc[ii] and (observed not in (1,2) or trigger==d.hit_utc_ms.iloc[ii]);rows.append({'fold':fold['fold'],'block':name,'decision_utc':pd.Timestamp(t[ii],unit='ms',tz='UTC').isoformat(),'outcome':int(observed),'within_block':bool(t[ii]+600200<hi),'actual_feature_future_perturbation':'pass'})
(P/'results/boundary_feature_checks.json').write_text(json.dumps(rows,indent=2));print('BOUNDARY_FEATURE_CHECKS_PASS',len(rows))
