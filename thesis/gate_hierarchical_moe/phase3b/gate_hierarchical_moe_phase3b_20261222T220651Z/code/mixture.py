"""Dense four-expert mixture arithmetic and deterministic seed mapping."""
import hashlib
import numpy as np
import torch
from torch import nn

def seed_for(fold,seed,model,purpose,epoch):
 if fold not in (1,2,3) or seed not in (42,43,44) or purpose not in ('init','order') or (purpose=='init' and epoch!=0) or (purpose=='order' and epoch<1):raise ValueError('invalid deterministic seed fields')
 text=f'p3a|{fold}|{seed}|{model}|{purpose}|{epoch}';return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8],'big')%(2**63)

def expert(fold,seed,model):
 if model not in ('E1','E2','E3','E4','S'):raise ValueError('invalid expert identifier')
 with torch.random.fork_rng(devices=[]):
  torch.manual_seed(seed_for(fold,seed,model,'init',0));width=40 if model=='S' else 8;return nn.Sequential(nn.Linear(9,width),nn.Tanh(),nn.Linear(width,1)).double()

def gate(fold,seed,model):
 if model not in ('A','N'):raise ValueError('invalid gate identifier')
 with torch.random.fork_rng(devices=[]):
  torch.manual_seed(seed_for(fold,seed,model,'init',0))
  net=nn.Sequential(nn.Linear(5,4)) if model=='A' else nn.Sequential(nn.Linear(5,8),nn.Tanh(),nn.Linear(8,4))
  nn.init.zeros_(net[-1].weight);nn.init.zeros_(net[-1].bias);return net.double()

def aggregate(probs,weights,b):
 p=np.asarray(probs,dtype=np.float64);w=np.asarray(weights,dtype=np.float64);b=np.asarray(b,dtype=np.float64)
 if p.ndim!=2 or p.shape[1]!=4 or w.shape!=p.shape or b.shape!=(len(p),):raise ValueError('expected expert and weight arrays [N,4] and breakout [N]')
 if not all(np.isfinite(v).all() and ((0<=v)&(v<=1)).all() for v in (p,w,b)) or not np.allclose(w.sum(axis=1),1.,rtol=0,atol=1e-12):raise ValueError('invalid mixture inputs')
 q=np.sum(w*p,axis=1);joint=np.column_stack((b*q,b*(1-q),1-b))
 if not np.allclose(joint.sum(axis=1),1,rtol=0,atol=1e-12) or np.any(q<p.min(axis=1)-1e-12) or np.any(q>p.max(axis=1)+1e-12):raise ValueError('mixture invariant failure')
 return q,joint

def gate_loss(logits,expert_logits,target):
 if logits.ndim!=2 or logits.shape[1]!=4 or expert_logits.shape!=logits.shape or target.shape!=(len(logits),1):raise ValueError('invalid gate loss shapes')
 e=expert_logits.detach();sign=2*target-1
 # log-sum-exp of log weights and the likelihood of each observed side.
 value=torch.logsumexp(torch.log_softmax(logits,dim=1)+torch.nn.functional.logsigmoid(sign*e),dim=1)
 return -value.mean()

def vote_groups(probs):
 p=np.asarray(probs,dtype=np.float64)
 if p.ndim!=2 or p.shape[1]!=4 or not np.isfinite(p).all() or ((p<0)|(p>1)).any():raise ValueError('invalid bank')
 return np.sum(p>.5,axis=1).astype(np.int8),np.sum(p==.5,axis=1).astype(np.int8)
