"""Phase 3B matched-start joint mixtures with selectable epoch zero.

This module has no historical-data or launch side effects. Callers must
provide authenticated initial tensors and temporally purged B samples.
"""
import copy,hashlib,json,os,random
from pathlib import Path
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from mixture import expert,gate,seed_for
from phase3b_registry import TASKS,PARAMETERS

def digest(path):
 h=hashlib.sha256()
 with Path(path).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()

def atomic_json(path,obj):
 path=Path(path);tmp=path.with_name(path.name+'.tmp');tmp.write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n');os.replace(tmp,path)

class System(nn.Module):
 def __init__(self,fold,seed,arm,states):
  super().__init__()
  if arm not in TASKS:raise ValueError('not an optimisation task')
  self.arm=arm
  if arm=='Sj':
   self.single=expert(fold,seed,'S');self.single.load_state_dict(states['S'],strict=True);self.bank=nn.ModuleList();self.router=None
  else:
   self.bank=nn.ModuleList([expert(fold,seed,n) for n in ('E1','E2','E3','E4')])
   for name,model in zip(('E1','E2','E3','E4'),self.bank):model.load_state_dict(states[name],strict=True)
   if arm in ('Af','Nf'):
    for p in self.bank.parameters():p.requires_grad_(False)
   self.router=gate(fold,seed,arm[0]) if arm[0] in ('A','N') else None
  actual=sum(p.numel() for p in self.parameters() if p.requires_grad)
  if actual!=PARAMETERS[arm]:raise ValueError(f'wrong trainable parameter count for {arm}: {actual}')
 def forward(self,x,h):
  if self.arm=='Sj':return self.single(x),None
  logits=torch.cat([m(x) for m in self.bank],dim=1)
  g=self.router(h) if self.router is not None else torch.zeros_like(logits)
  return logits,g
 def loss(self,x,h,y):
  logits,g=self(x,h);target=y.reshape(-1,1)
  if self.arm=='Sj':return F.binary_cross_entropy_with_logits(logits,target)
  return -torch.logsumexp(F.log_softmax(g,dim=1)+F.logsigmoid((2*target-1)*logits),dim=1).mean()
 def probability(self,x,h):
  logits,g=self(x,h)
  if self.arm=='Sj':return torch.sigmoid(logits).reshape(-1)
  return (torch.softmax(g,dim=1)*torch.sigmoid(logits)).sum(dim=1)

def sample(data):
 x,h,y=(np.asarray(a,dtype=np.float64) for a in data)
 if x.ndim!=2 or x.shape[1]!=9 or h.shape!=(len(x),5) or y.shape!=(len(x),) or not len(x) or not all(np.isfinite(a).all() for a in (x,h,y)) or not np.isin(y,[0.,1.]).all():raise ValueError('invalid B sample')
 return tuple(torch.from_numpy(np.ascontiguousarray(a)) for a in (x,h,y))

def fit(fold,seed,arm,states,train,validation,*,fingerprint,checkpoint_dir,max_epochs=300,patience=20,min_improvement=1e-7,batch_size=512,interrupt_after=None):
 if not fingerprint or arm not in TASKS or not 1<=max_epochs<=300 or patience<1 or batch_size<1:raise ValueError('invalid task identity or budget')
 torch.set_num_threads(1);torch.use_deterministic_algorithms(True);tr=sample(train);va=sample(validation);net=System(fold,seed,arm,states);optimizer=torch.optim.Adam([p for p in net.parameters() if p.requires_grad],lr=.001,betas=(.9,.999),eps=1e-8,weight_decay=0)
 spec={'fold':fold,'seed':seed,'arm':arm,'fingerprint':fingerprint,'max_epochs':max_epochs,'patience':patience,'min_improvement':min_improvement,'batch_size':batch_size,'optimizer':'Adam:0.001:0.9:0.999:1e-8:0'}
 root=Path(checkpoint_dir);root.mkdir(parents=True,exist_ok=True);head=root/'HEAD.json';history=[];updates=0;best_state=None;stale=0;best_epoch=0;epoch0=0
 def measure():
  net.eval()
  with torch.no_grad():
   l=float(net.loss(*va));pred=net.probability(va[0],va[1]);spread=float(pred.max()-pred.min());sat=float(((pred<1e-6)|(pred>1-1e-6)).double().mean())
  if not np.isfinite([l,spread,sat]).all():raise ArithmeticError('nonfinite validation')
  return l,spread,sat
 def save(epoch,order_hash):
  state={'spec':spec,'epoch':epoch,'model':net.state_dict(),'optimizer':optimizer.state_dict(),'best_state':best_state,'best_loss':best,'best_epoch':best_epoch,'stale':stale,'updates':updates,'history':history,'order_sha256':order_hash,'torch_rng':torch.get_rng_state(),'numpy_rng':np.random.get_state(),'python_rng':random.getstate()};filename=f'epoch_{epoch:03d}.pt';target=root/filename;tmp=root/(filename+'.tmp');torch.save(state,tmp);os.replace(tmp,target);atomic_json(head,{'file':filename,'sha256':digest(target),'epoch':epoch,'fingerprint':fingerprint});print('PHASE3B_CHECKPOINT',fold,seed,arm,epoch,'best',best_epoch,'updates',updates,flush=True)
 if head.exists():
  ptr=json.loads(head.read_text());cp=root/ptr['file']
  if cp.parent!=root or not cp.is_file() or digest(cp)!=ptr['sha256']:raise ValueError('checkpoint checksum')
  st=torch.load(cp,map_location='cpu',weights_only=False)
  if st['spec']!=spec:raise ValueError('checkpoint fingerprint or specification mismatch')
  net.load_state_dict(st['model']);optimizer.load_state_dict(st['optimizer']);torch.set_rng_state(st['torch_rng']);np.random.set_state(st['numpy_rng']);random.setstate(st['python_rng']);epoch0=st['epoch'];best=st['best_loss'];best_epoch=st['best_epoch'];best_state=st['best_state'];stale=st['stale'];updates=st['updates'];history=st['history']
 else:
  best,spread,sat=measure()
  with torch.no_grad():initial_train=float(net.loss(*tr))
  if not np.isfinite(initial_train):raise ArithmeticError('nonfinite epoch-zero training loss')
  best_state=copy.deepcopy(net.state_dict());history.append({'epoch':0,'validation_loss':best,'probability_spread':spread,'saturation':sat,'updates':0,'train_loss':initial_train,'gradient_norms':{},'permutation_sha256':None});save(0,None)
  if interrupt_after==0:raise InterruptedError('controlled epoch-zero interruption')
 for epoch in range(epoch0+1,max_epochs+1):
  if stale>=patience:break
  gen=torch.Generator(device='cpu');gen.manual_seed(seed_for(fold,seed,'AN','order',epoch));order=torch.randperm(len(tr[0]),generator=gen);order_hash=hashlib.sha256(order.numpy().tobytes()).hexdigest();summed=0.;gradient={};net.train()
  for i in range(0,len(order),batch_size):
   idx=order[i:i+batch_size];optimizer.zero_grad(set_to_none=True);loss=net.loss(*(v[idx] for v in tr))
   if not torch.isfinite(loss):raise ArithmeticError('nonfinite training loss')
   loss.backward()
   for name,p in net.named_parameters():
    if p.requires_grad:
     if p.grad is None or not torch.isfinite(p.grad).all():raise ArithmeticError('missing or nonfinite gradient: '+name)
     norm=float(torch.linalg.vector_norm(p.grad));gradient[name]=max(gradient.get(name,0.),norm)
   optimizer.step();updates+=1;summed+=float(loss.detach())*len(idx)
  vl,spread,sat=measure()
  if vl<best-min_improvement:best=vl;best_epoch=epoch;best_state=copy.deepcopy(net.state_dict());stale=0
  else:stale+=1
  history.append({'epoch':epoch,'train_loss':summed/len(tr[0]),'validation_loss':vl,'probability_spread':spread,'saturation':sat,'updates':updates,'gradient_norms':gradient,'permutation_sha256':order_hash});save(epoch,order_hash)
  if interrupt_after==epoch:raise InterruptedError('controlled epoch interruption')
 net.load_state_dict(best_state);net.eval()
 return net,{'best_epoch':best_epoch,'best_loss':best,'final_epoch':history[-1]['epoch'],'cap_hit':history[-1]['epoch']==max_epochs,'epoch_zero_won':best_epoch==0,'updates':updates,'history':history}
