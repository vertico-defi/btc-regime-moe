"""Run selected gates, C calibration and independent chronological E replays."""
from pathlib import Path
import sys,json,time,os
import numpy as np,pandas as pd,torch
from scipy.special import expit,logit
P=Path(__file__).resolve().parent;B=P.parent/'gate_hierarchical_moe';sys.path.insert(0,str(B))
from gate_training import run
from simulator import replay
from decimal_midpoint import DecimalMidpoint

def clean(x):
 if isinstance(x,dict):return {str(k):clean(v) for k,v in x.items()}
 if isinstance(x,(tuple,list)):return [clean(v) for v in x]
 if isinstance(x,np.generic):return clean(x.item())
 if isinstance(x,float) and not np.isfinite(x):return None
 return x

def evaluate(fold,seed,budget,dest,*,pilot=False):
 sp=json.loads((B/'split_manifest.json').read_text())['folds'][fold-1];lo,hi=[int(pd.Timestamp(s).timestamp()*1000) for s in sp['E']]
 if pilot:hi=lo+86400000
 saved=np.load(dest/'shared_predictions.npz');ts=saved['timestamp'];take=(ts>=lo)&(ts<hi);times=ts[take];b=saved['b'][take];cfg=json.loads((B/f'runs/phase1/fold{fold}_seed{seed}/transforms.json').read_text());bc=cfg['breakout_calibration'];bcali=expit(bc['slope']*logit(np.clip(b,1e-12,1-1e-12))+bc['intercept']);cutoff=cfg['training_hit_prevalence'];mid=np.memmap(B/'../../studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64');base=1625097600000;i=(lo-base)//100;j=(hi-base)//100;exact=DecimalMidpoint()
 for arm in ('affine_real','affine_neutral','nonlinear_real','nonlinear_neutral'):
  pp=np.load(dest/(arm+'_forecast.npz'));assert np.array_equal(pp['timestamp'],ts)
  for mode in ('raw','calibrated'):
   target=dest/f'{arm}_{mode}_replay.json'
   if target.exists():
    obj=json.loads(target.read_text());assert obj['complete'];continue
   d=pp['direction'][take] if mode=='raw' else pp['calibrated_direction'][take];bb=b if mode=='raw' else bcali;assert np.isfinite(d).all() and np.isfinite(bb).all();assert ((d>=0)&(d<=1)&(bb>=0)&(bb<=1)).all();joint=np.column_stack((bb*d,bb*(1-d),1-bb));assert np.allclose(joint.sum(1),1)
   decisions={int(t//100):(float(x),float(y)) for t,x,y in zip(times,bb,d)};t0=time.monotonic();r=replay(mid[i:j],decisions,cutoff,start_slot=lo//100,end_boundary_price=float(mid[j]),decimal_direction=exact.direction,grid_origin_ms=0)
   if not r['complete']:raise RuntimeError('unresolved replay '+repr(r.get('reason')))
   r.update(fold=fold,seed=seed,budget=budget,arm=arm,mode=mode,elapsed_seconds=time.monotonic()-t0);tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps(clean(r),allow_nan=False));os.replace(tmp,target);print('REPLAY_DONE',fold,seed,budget,arm,mode,'seconds',round(r['elapsed_seconds'],2),flush=True)

def pilot(dest,*,interrupt=False):
 run(1,42,2,out_override=dest,interrupt=interrupt);evaluate(1,42,2,Path(dest),pilot=True)
