"""Fit the registered disagreement gate and constant without reading scoring outcomes."""
import hashlib,json
from pathlib import Path
import numpy as np,pandas as pd
from scipy.optimize import minimize
from scipy.special import expit
from midpoint_horizons import FOLDS
ROOT=Path('runs/expert_disagreement_gate');ROOT.mkdir(parents=True,exist_ok=True);rows=[]
for fold,stop in FOLDS:
 start=pd.Timestamp(fold,tz='UTC');boundary=start+pd.Timedelta(days=30);a=start.value//1000;b=boundary.value//1000;prev=None
 for seed in (11,23,37):
  path=Path(f'runs/full_experts/{fold}_{seed}_moe_forecasts.parquet');f=pd.read_parquet(path,columns=['t','actual_change','generalist_prediction','specialist_prediction'],filters=[('t','>=',a),('t','<',b-60_000_000)]);t=f.t.to_numpy('int64');assert len(t)>1000 and np.all(t+60_000_000<b)
  if prev is not None:assert np.array_equal(prev,t)
  prev=t;y=f.actual_change.to_numpy('float64');g=f.generalist_prediction.to_numpy('float64');s=f.specialist_prediction.to_numpy('float64');delta=s-g;raw=np.column_stack([delta,abs(delta)]);mean=raw.mean(0);std=raw.std(0);std[std<1e-12]=1;X=np.column_stack([np.ones(len(t)),(raw-mean)/std]);
  def fun(beta):
   w=expit(X@beta);err=g+w*delta-y;objective=float(np.mean(abs(err)));grad=X.T@(np.sign(err)*delta*w*(1-w))/len(y);return objective,grad
  opt=minimize(fun,np.zeros(3),method='L-BFGS-B',jac=True,bounds=[(-20,20)]*3,options={'maxiter':500,'ftol':1e-12,'gtol':1e-8,'maxls':40});assert opt.success,(fold,seed,opt.message);nz=delta!=0
  if nz.any():
   ratios=(y[nz]-g[nz])/delta[nz];weight=abs(delta[nz]);order=np.argsort(ratios);j=np.searchsorted(np.cumsum(weight[order]),weight.sum()/2,side='left');alpha=float(np.clip(ratios[order[j]],0,1))
  else:alpha=.5
  item={'fold':fold,'seed':seed,'calibration_start':fold,'scoring_start':boundary.isoformat(),'calibration_n':len(t),'calibration_timestamps_sha256':hashlib.sha256(np.ascontiguousarray(t,dtype='<i8').tobytes()).hexdigest(),'feature_mean':mean.tolist(),'feature_std':std.tolist(),'coefficients':opt.x.tolist(),'optimizer_iterations':int(opt.nit),'optimizer_message':str(opt.message),'calibration_gate_mae':float(opt.fun),'constant_weight':alpha,'calibration_constant_mae':float(np.mean(abs(g+alpha*delta-y)))};rows.append(item);print('phase=calibration_complete',json.dumps(item),flush=True)
Path('reports/expert-disagreement-calibration.json').write_text(json.dumps({'protocol_commit':'4c32aca','rows':rows},indent=2)+'\n')
