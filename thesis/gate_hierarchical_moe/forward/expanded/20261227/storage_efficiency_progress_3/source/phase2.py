"""Frozen Phase 2 two-head and direct-classifier inference; no fitting."""
import hashlib,json
from pathlib import Path
import numpy as np
import torch
from scipy.special import expit
ROOT=Path(__file__).resolve().parents[1];P=ROOT.parent/'gate_hierarchical_moe_phase2_20261221T095433Z';SHA='dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def readj(p):return json.loads(p.read_text())
class Models:
 def __init__(self):
  config=P/'CONFIG_FROZEN.json'
  if sha(config)!=SHA or readj(config).get('status')!='frozen_complete':raise ValueError('Phase 2 design')
  checks=readj(config)['artifact_sha256']
  def checked(rel):
   p=P/rel
   if sha(p)!=checks[rel]:raise ValueError('Phase 2 artifact '+rel)
   return readj(p)
  self.head=checked('heads/fold3.json');self.k=float(checked('gates/fold3_K.json')['weight']);self.gates={}
  for seed in (42,43,44):
   for arm in ('A','N','A0','N0'):
    rel=f'gates/fold3_seed{seed}_{arm}.json';m=checked(rel);cp=P/f'checkpoints/fold3_seed{seed}_{arm}.pt'
    if sha(cp)!=m['checkpoint_sha256'] or sha(cp)!=checks[str(cp.relative_to(P))]:raise ValueError('gate checkpoint binding')
    weights=m['weights'];dims=(5,1) if arm.startswith('A') else (5,8,1);pairs=[]
    for i,(din,dout) in enumerate(zip(dims,dims[1:])):
     w=torch.as_tensor(weights[f'{2*i}.weight'],dtype=torch.float64);b=torch.as_tensor(weights[f'{2*i}.bias'],dtype=torch.float64)
     if tuple(w.shape)!=(dout,din) or tuple(b.shape)!=(dout,) or not torch.isfinite(w).all() or not torch.isfinite(b).all():raise ValueError('gate tensor')
     pairs.append((w,b))
    self.gates[(seed,arm)]=pairs
 def predict(self,row,seed):
  f=row['original'];x=np.asarray(row['X0'],dtype=np.float64);h=x[4:];d=self.head['direct'];scale=np.asarray(d['scale']);z=(x-np.asarray(d['mean']))/scale;z[np.asarray(d['constant'],dtype=bool)]=0.;coef=np.asarray(d['coefficients']);pt=float(expit(float(self.head['gains']['T']['gain'])*f['T']));pm=float(expit(float(self.head['gains']['M']['gain'])*f['R']));pu=float(expit(coef[0]+z@coef[1:]));out={'T':pt,'M':pm,'F':.5*pt+.5*pm,'K':self.k*pt+(1-self.k)*pm,'U':pu}
  for arm in ('A','N','A0','N0'):
   v=torch.from_numpy(np.ascontiguousarray(h)).reshape(1,-1);layers=self.gates[(seed,arm)]
   with torch.no_grad():
    for w,b in layers[:-1]:v=torch.tanh(torch.nn.functional.linear(v,w,b))
    w,b=layers[-1];a=float(torch.sigmoid(torch.nn.functional.linear(v,w,b)).item())
   out[arm]=a*pt+(1-a)*(.5 if arm.endswith('0') else pm)
  if any(not np.isfinite(v) or not 0<=v<=1 for v in out.values()):raise ValueError('Phase 2 probabilities')
  return out
