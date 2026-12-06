import sys
from pathlib import Path
from argparse import Namespace
import numpy as np,pandas as pd
sys.path.insert(0,'src')
from study import load,features,STEP
from midpoint_analysis import fold_mask
from historical_targets import midpoint_target,split_masks
from midpoint_horizons import FOLDS
D,P=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));dep=pd.concat([pd.read_parquet(Path('runs/historical_depth')/p[0].name,columns=['t']+[f'{v}_depth{i}' for v in ('gate','okx') for i in range(3)]) for p in P]);D=D.merge(dep,on='t',how='left',validate='one_to_one');flow=pd.concat([pd.read_parquet(Path('runs/trade_direction')/p[0].name) for p in P]);D=D.merge(flow,on='t',how='left',validate='one_to_one');t=D.t.to_numpy('int64');x,v=features(D,336);mask,_=fold_mask(D,x,v);dep=D[[f'{venue}_depth{i}' for venue in ('gate','okx') for i in range(3)]].to_numpy('float32');past=np.r_[False,np.isfinite(x[:-1,8:]).all(1)&np.isfinite(dep[:-1,3:]).all(1)];actual,ok=midpoint_target(t,D.mid.to_numpy(float),D.gvalid.fillna(False),2);gd=D.gate_direction.to_numpy('float32');od=D.okx_direction.to_numpy('float32');prior=np.r_[False,(np.diff(t)==STEP)&np.isfinite(od[:-1])];old=mask&np.isfinite(dep).all(1)&past&ok&np.isfinite(gd)&np.isfinite(od)&prior;prev=np.r_[False,v[:-1]&(np.diff(t)==STEP)];px=np.r_[False,np.isfinite(x[:-1,8:]).all(1)&np.isfinite(od[:-1])];bad=(t>=pd.Timestamp('2025-06-05T02:00:00Z').value//1000)&(t<pd.Timestamp('2025-06-05T03:00:00Z').value//1000);new=v&prev&px&np.isfinite(x).all(1)&np.isfinite(gd)&np.isfinite(od)&~bad&ok
for start,stop in FOLDS:
 inner=(pd.Timestamp(start,tz='UTC')-pd.Timedelta(days=30)).strftime('%Y-%m-%d');a=split_masks(t,t+2*STEP,old,inner,start,stop);b=split_masks(t,t+2*STEP,new,inner,start,stop);print(start,[(int(x.sum()),int(y.sum()),int((x^y).sum())) for x,y in zip(a,b)],flush=True)
