"""Optimize the archived heads' B-fit scalar mixture on the closed interval."""
from pathlib import Path
import json,sys,numpy as np,pandas as pd,torch
from scipy.special import expit
from scipy.optimize import minimize_scalar
P=Path(__file__).resolve().parent;B=P.parent/'gate_hierarchical_moe';sys.path.insert(0,str(B));from phase1_models import Head
D=pd.read_csv(B/'data/phase0_corrected.csv');V=pd.read_csv(B/'data/features.csv');assert np.array_equal(D.decision_utc_ms,V.decision_utc_ms);t=D.decision_utc_ms.to_numpy('int64');spec=json.loads((B/'split_manifest.json').read_text());rows=[];torch.set_num_threads(1)
for fold in spec['folds']:
 f=fold['fold'];a,b=[int(pd.Timestamp(s).timestamp()*1000) for s in fold['B']];cut=a+int((b-a)*.85);hit=D.outcome.isin([1,2]).to_numpy();base=D.eligible_at_t.to_numpy(bool)&D.label_observed.to_numpy(bool)&hit;tr=base&(t>=a)&(t<cut)&(t+600200<cut);va=base&(t>=cut)&(t+600200<b);keep=tr|va;inds=np.flatnonzero(keep);y=(D.outcome.to_numpy()[inds]==1).astype(float);T=V.trend.to_numpy()[inds];Z=V.z.to_numpy()[inds];train=tr[inds];val=va[inds]
 for seed in (42,43,44):
  path=B/f'runs/phase1/fold{f}_seed{seed}';mods=[]
  for kind in ('trend','reversion'):
   m=Head(kind);o=torch.load(path/f'{kind}_best.pt',map_location='cpu',weights_only=False);m.load_state_dict(o['model']);mods.append(m)
  with torch.no_grad():
   x=torch.zeros((len(T),3),dtype=torch.float32);tt=torch.tensor(T[:,None],dtype=torch.float32);zz=torch.tensor(Z[:,None],dtype=torch.float32);p,q=[torch.sigmoid(m(x,tt,zz)).numpy().ravel().astype(float) for m in mods]
  def loss(a,mask):
   r=np.clip(a*p[mask]+(1-a)*q[mask],1e-12,1-1e-12);return float(np.mean(-y[mask]*np.log(r)-(1-y[mask])*np.log1p(-r)))
  sol=minimize_scalar(lambda a:loss(a,train),bounds=(0,1),method='bounded',options={'xatol':1e-12});candidates=[0.,1.,float(sol.x)];opt=min(candidates,key=lambda x:loss(x,train));g=torch.load(path/'gate_constant_best.pt',weights_only=False,map_location='cpu');old=expit(float(g['model']['intercept']));rows.append(dict(fold=f,seed=seed,selected_epoch=g['epoch'],selected_weight=old,train_optimum=opt,selected_train_loss=loss(old,train),optimum_train_loss=loss(opt,train),selected_validation_loss=loss(old,val),optimum_validation_loss=loss(opt,val),n_train=int(train.sum()),n_val=int(val.sum()),solver_success=bool(sol.success)))
pd.DataFrame(rows).to_csv(P/'results/constant_convergence.csv',index=False);print('CONSTANT_DIAGNOSTICS',len(rows),flush=True)
