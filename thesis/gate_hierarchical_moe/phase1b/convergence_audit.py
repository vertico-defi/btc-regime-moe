"""Nonnegative directional logistic-likelihood diagnostic; no checkpoint changes."""
from pathlib import Path
import json,numpy as np,pandas as pd,torch
from scipy.special import expit
from scipy.optimize import brentq
P=Path(__file__).resolve().parent;B=P.parent/'gate_hierarchical_moe';d=pd.read_csv(B/'data/phase0_corrected.csv');v=pd.read_csv(B/'data/features.csv');assert np.array_equal(d.decision_utc_ms,v.decision_utc_ms);t=d.decision_utc_ms.to_numpy('int64');spec=json.loads((B/'split_manifest.json').read_text());out=[]
def ms(x):return int(pd.Timestamp(x).timestamp()*1000)
for fold in spec['folds']:
 f=fold['fold'];a,b=map(ms,fold['A']);cut=a+int((b-a)*.85);hit=d.outcome.isin([1,2]).to_numpy();base=d.eligible_at_t.to_numpy(bool)&d.label_observed.to_numpy(bool)&hit;train=base&(t>=a)&(t<cut)&(t+600200<cut);val=base&(t>=cut)&(t+600200<b);y=(d.outcome.to_numpy()==1).astype(float)
 for kind in ('trend','reversion'):
  x=v['trend' if kind=='trend' else 'z'].to_numpy()*(1 if kind=='trend' else -1);xt=x[train];yt=y[train];xv=x[val];yv=y[val]
  def grad(g):return float(np.mean((expit(g*xt)-yt)*xt))
  if grad(0)>=0:opt=0.;status='boundary_zero'
  else:
   hi=1.
   while grad(hi)<0 and hi<1e6:hi*=2
   if grad(hi)<0:opt=hi;status='unbounded_or_numerically_saturated'
   else:opt=brentq(grad,0,hi,xtol=1e-12);status='interior'
  loss=lambda g,x,y:float(np.mean(np.logaddexp(0,g*x)-y*g*x))
  for seed in (42,43,44):
   p=B/f'runs/phase1/fold{f}_seed{seed}/{kind}_best.pt';m=torch.load(p,weights_only=False,map_location='cpu');theta=float(m['model']['gain']);old=float(np.logaddexp(0,theta));out.append({'fold':f,'seed':seed,'head':kind,'selected_epoch':m['epoch'],'selected_gain':old,'train_optimum_gain':opt,'optimum_status':status,'gradient_at_optimum':grad(opt),'selected_train_loss':loss(old,xt,yt),'optimum_train_loss':loss(opt,xt,yt),'selected_validation_loss':loss(old,xv,yv),'optimum_validation_loss':loss(opt,xv,yv),'n_train_hits':len(xt),'n_validation_hits':len(xv)})
pd.DataFrame(out).to_csv(P/'results/directional_convergence.csv',index=False);print('DIRECTIONAL_DIAGNOSTICS',len(out),flush=True)
