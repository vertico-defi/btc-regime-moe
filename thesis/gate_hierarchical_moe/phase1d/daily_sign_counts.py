"""Per-date raw signed-signal counts, including every validation calendar day."""
from pathlib import Path
import json,numpy as np,pandas as pd
P=Path(__file__).resolve().parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';C=ROOT/'experiments/gate_hierarchical_moe_phase1c_20261219T170338Z';BASE=1625097600000;start=1640995200000;end=1722470400000;skip=(start-BASE)//60000;n=(end-start)//60000;d=pd.read_csv(A/'data/phase0_corrected.csv',skiprows=range(1,int(skip)+1),nrows=int(n));f=pd.read_csv(A/'data/features.csv',skiprows=range(1,int(skip)+1),nrows=int(n));t=d.decision_utc_ms.to_numpy('int64');assert np.array_equal(t,f.decision_utc_ms);T=f.trend.to_numpy();Z=f.z.to_numpy();eligible=d.eligible_at_t.to_numpy(bool)&np.isfinite(T)&np.isfinite(Z)&np.isfinite(f.log_vol.to_numpy());obs=d.label_observed.to_numpy(bool);o=d.outcome.to_numpy();y=o==1;hit=np.isin(o,[1,2]);grid=np.memmap(ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64');splits=json.loads((C/'SPLITS.json').read_text());cut=json.loads((C/'GROUP_THRESHOLDS.json').read_text());daily=pd.read_csv(P/'results/daily.csv');rows=[]
for sp in splits:
 fold=sp['fold'];c,e=sp['milliseconds'][2:];idx=np.flatnonzero(eligible&obs&hit&(t>=c)&(t+600200<e));v=np.empty(len(idx))
 for i in range(0,len(idx),8192):
  ii=idx[i:i+8192];slots=((t[ii]-BASE)//100)[:,None]-600*np.arange(30,-1,-1)[None,:];v[i:i+len(ii)]=np.diff(np.log(np.asarray(grid[slots])),axis=1).std(axis=1,ddof=0)
 prod=T[idx]*Z[idx];D=prod>0;S=prod<0;zero=prod==0;correctT=((T[idx]>0)&y[idx])|((T[idx]<0)&~y[idx]);correctR=((-Z[idx]>0)&y[idx])|((-Z[idx]<0)&~y[idx]);correctZ=((Z[idx]>0)&y[idx])|((Z[idx]<0)&~y[idx]);days=t[idx]//86400000
 for row in daily[daily.fold==fold].itertuples():
  day=int(pd.Timestamp(row.date,tz='UTC').timestamp()//86400);z=days==day;assert int(z.sum())==row.hits
  rows.append({'fold':fold,'date':row.date,'hits':int(z.sum()),'observed_eligible':int(row.observed_eligible),'hit_rate':row.hits/row.observed_eligible if row.observed_eligible else None,'disagree':int((z&D).sum()),'agree':int((z&S).sum()),'zero_product':int((z&zero).sum()),'correct_T':int((z&correctT).sum()),'correct_minus_Z':int((z&correctR).sum()),'correct_plus_Z':int((z&correctZ).sum()),'disagree_low':int((z&D&(v<=cut[str(fold)])).sum()),'disagree_high':int((z&D&(v>cut[str(fold)])).sum())})
pd.DataFrame(rows).to_csv(P/'results/daily_sign_counts.csv',index=False);print('DAILY_SIGN_COUNTS_PASS',len(rows))
