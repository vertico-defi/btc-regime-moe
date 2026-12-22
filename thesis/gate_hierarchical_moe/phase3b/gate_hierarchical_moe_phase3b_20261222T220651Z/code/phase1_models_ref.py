"""Frozen-head Phase 1 predictive modules; no future data or trading logic."""
import torch
from torch import nn
import torch.nn.functional as F

class Head(nn.Module):
 def __init__(self,kind):
  super().__init__();self.kind=kind
  if kind=='breakout': self.linear=nn.Linear(3,1)
  elif kind=='free': self.linear=nn.Linear(5,1)
  elif kind in ('trend','reversion'): self.gain=nn.Parameter(torch.tensor(0.))
  else: raise ValueError(kind)
 def forward(self,c,t,z):
  if self.kind=='breakout': return self.linear(c)
  if self.kind=='free': return self.linear(torch.cat([t,z,c],dim=1))
  return F.softplus(self.gain)*(t if self.kind=='trend' else -z)

class Gate(nn.Module):
 def __init__(self,kind):
  super().__init__();self.kind=kind
  if kind=='constant':self.intercept=nn.Parameter(torch.zeros(1))
  elif kind=='affine':self.net=nn.Linear(3,1)
  elif kind=='nonlinear':self.net=nn.Sequential(nn.Linear(3,8),nn.Tanh(),nn.Linear(8,1))
  else:raise ValueError(kind)
 def forward(self,c):return torch.sigmoid(self.intercept.expand(c.shape[0],1) if self.kind=='constant' else self.net(c))

def gate_loss(gate,c,trend,reversion,up):
 a=gate(c);p=a*trend.detach()+(1-a)*reversion.detach();return F.binary_cross_entropy(p.clamp(1e-7,1-1e-7),up)

def fit_model(model, train, validation, loss_fn, *, seed=42, epochs=50, batch=512, lr=.001, patience=6):
 """Return best state/history; caller must construct purged chronological arrays."""
 import copy,numpy as np
 torch.manual_seed(seed); opt=torch.optim.Adam(model.parameters(),lr=lr);best=float('inf');best_state=None;bad=0;history=[];gen=torch.Generator().manual_seed(seed)
 for epoch in range(epochs):
  model.train(); permutation=torch.randperm(len(train[0]),generator=gen)
  for idx in permutation.split(batch):
   opt.zero_grad();loss=loss_fn(model,*[x[idx] for x in train]);
   if not torch.isfinite(loss):raise ValueError('nonfinite training loss')
   loss.backward();opt.step()
  model.eval()
  with torch.no_grad(): value=float(loss_fn(model,*validation))
  if not np.isfinite(value):raise ValueError('nonfinite validation loss')
  history.append(value)
  if value<best-1e-7:best=value;best_state=copy.deepcopy(model.state_dict());bad=0;best_epoch=epoch+1
  else:bad+=1
  if bad>=patience:break
 model.load_state_dict(best_state);return {'best_epoch':best_epoch,'stopping_epoch':len(history),'validation_history':history,'best_loss':best}

def calibrate(prob,target,*,intercept=False,penalty=1e-4):
 """Positive-slope logistic calibration, identity on missing class/constant input."""
 import numpy as np
 from scipy.optimize import minimize
 from scipy.special import expit, logit
 p=np.asarray(prob,dtype=float).reshape(-1);y=np.asarray(target,dtype=float).reshape(-1)
 if len(p)==0 or len(np.unique(y))<2 or np.ptp(p)<1e-12:return {'slope':1.,'intercept':0.,'fallback':'insufficient_classes_or_constant'}
 x=logit(np.clip(p,1e-12,1-1e-12))
 def objective(v):
  slope=np.exp(v[0]);bias=v[1] if intercept else 0.;z=slope*x+bias
  return float(np.mean(np.logaddexp(0,z)-y*z)+penalty*((slope-1)**2+bias*bias))
 res=minimize(objective,np.zeros(2 if intercept else 1),method='BFGS')
 if not res.success or not np.isfinite(res.fun):return {'slope':1.,'intercept':0.,'fallback':str(res.message)}
 return {'slope':float(np.exp(res.x[0])),'intercept':float(res.x[1]) if intercept else 0.,'fallback':None}

def fit_resumable(model,train,validation,loss_fn,checkpoint,*,fingerprint,seed=42,epochs=50,batch=512,lr=.001,patience=6,interrupt_after_checkpoint=False):
 """Atomic epoch-boundary resume with model, optimizer and permutation RNG state.

Caller fingerprints data, losses, split, and configuration. Training replays at
most an incomplete epoch after interruption; never loads untrusted checkpoints.
"""
 import os,copy,random,time
 import numpy as np
 from pathlib import Path
 path=Path(checkpoint);path.parent.mkdir(parents=True,exist_ok=True)
 torch.manual_seed(seed);np.random.seed(seed);random.seed(seed)
 opt=torch.optim.Adam(model.parameters(),lr=lr);gen=torch.Generator().manual_seed(seed)
 state={'epoch':0,'best':float('inf'),'bad':0,'history':[],'best_epoch':0,'best_state':None}
 if path.exists():
  saved=torch.load(path,map_location='cpu',weights_only=False)
  if saved['fingerprint']!=fingerprint:raise ValueError('checkpoint fingerprint mismatch')
  model.load_state_dict(saved['model']);opt.load_state_dict(saved['optimizer']);gen.set_state(saved['sampler_rng']);torch.set_rng_state(saved['torch_rng']);np.random.set_state(saved['numpy_rng']);random.setstate(saved['python_rng']);state=saved['state']
 while state['epoch']<epochs and state['bad']<patience:
  started=time.monotonic(); model.train(); permutation=torch.randperm(len(train[0]),generator=gen);train_total=0.;train_n=0
  for idx in permutation.split(batch):
   opt.zero_grad();loss=loss_fn(model,*[x[idx] for x in train])
   if not torch.isfinite(loss):raise ValueError('nonfinite training loss')
   loss.backward();opt.step();train_total+=float(loss.detach())*len(idx);train_n+=len(idx)
  model.eval()
  with torch.no_grad():value=float(loss_fn(model,*validation))
  if not np.isfinite(value):raise ValueError('nonfinite validation loss')
  state['epoch']+=1;state['history'].append(value)
  if value<state['best']-1e-7:state.update(best=value,bad=0,best_epoch=state['epoch'],best_state=copy.deepcopy(model.state_dict()))
  else:state['bad']+=1
  saved={'fingerprint':fingerprint,'model':model.state_dict(),'optimizer':opt.state_dict(),'sampler_rng':gen.get_state(),'torch_rng':torch.get_rng_state(),'numpy_rng':np.random.get_state(),'python_rng':random.getstate(),'state':state}
  tmp=path.with_name(path.name+'.tmp');torch.save(saved,tmp);os.replace(tmp,path)
  if state['best_epoch']==state['epoch']:
   bestpath=path.with_name(path.stem+'_best.pt');tmp=bestpath.with_name(bestpath.name+'.tmp');torch.save({'fingerprint':fingerprint,'epoch':state['epoch'],'model':state['best_state'],'loss':value},tmp);os.replace(tmp,bestpath)
  print('TRAIN_EPOCH',str(path),'seed',seed,'epoch',state['epoch'],'training_loss',train_total/train_n,'validation_loss',value,'best',state['best'],'best_epoch',state['best_epoch'],'seconds',round(time.monotonic()-started,3),flush=True)
  if interrupt_after_checkpoint:raise InterruptedError('pilot deliberate checkpoint interruption')
 model.load_state_dict(state['best_state']);return state
