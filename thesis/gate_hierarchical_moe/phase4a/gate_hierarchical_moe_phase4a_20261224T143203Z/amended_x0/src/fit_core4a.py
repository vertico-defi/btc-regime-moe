"""Deterministic, epoch-committed Phase 3A neural fitting primitives.

This module has no main entry point and does not load historical data.
"""
import copy,hashlib,json,os,random
from pathlib import Path
import numpy as np,torch
from mixture4a import expert,gate,gate_loss,seed_for,EXPERT_WIDTHS,GATE_WIDTHS
from inputs4a import ROOT

def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def atomic_json(p,x):
 tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n');os.replace(tmp,p)
def data(x,y,logits=None,*,condition):
 x=np.asarray(x,dtype=np.float64);y=np.asarray(y,dtype=np.float64)
 if x.ndim!=2 or len(x)==0 or y.shape!=(len(x),) or not np.isfinite(x).all() or not np.isin(y,[0.,1.]).all():raise ValueError('invalid supervised sample')
 xx=torch.from_numpy(np.ascontiguousarray(x));yy=torch.from_numpy(np.ascontiguousarray(y[:,None]))
 if logits is None:
  if x.shape[1]!=EXPERT_WIDTHS[condition]:raise ValueError('expert input shape')
  return xx,yy
 q=np.asarray(logits,dtype=np.float64)
 if x.shape[1]!=GATE_WIDTHS[condition] or q.shape!=(len(x),4) or not np.isfinite(q).all():raise ValueError('gate context or frozen expert logits shape')
 return xx,yy,torch.from_numpy(np.ascontiguousarray(q)).detach()

def loss(model,batch,kind):
 x,y,*rest=batch;raw=model(x)
 return torch.nn.functional.binary_cross_entropy_with_logits(raw,y) if kind=='expert' else gate_loss(raw,rest[0],y)

def fit(fold,seed,model_id,train,validation,*,condition,fingerprint,checkpoint_dir,max_epochs=300,patience=20,min_improvement=1e-7,batch_size=512,interrupt_after=None,on_epoch=None):
 if condition not in EXPERT_WIDTHS or not fingerprint or model_id not in ('E1','E2','E3','E4','A','N') or max_epochs<1 or patience<1 or batch_size<1:raise ValueError('invalid fit spec')
 torch.set_num_threads(1);torch.use_deterministic_algorithms(True);kind='gate' if model_id in ('A','N') else 'expert';tr=data(*train,condition=condition);va=data(*validation,condition=condition);net=gate(fold,seed,model_id,condition) if kind=='gate' else expert(fold,seed,model_id,condition);opt=torch.optim.Adam(net.parameters(),lr=.001,betas=(.9,.999),eps=1e-8);path=Path(checkpoint_dir);
 if not path.resolve().is_relative_to(ROOT.resolve()):raise ValueError('checkpoints must stay in the Phase 4A workspace')
 path.mkdir(parents=True,exist_ok=True)
 spec={'condition':condition,'fold':fold,'seed':seed,'model':model_id,'kind':kind,'fingerprint':fingerprint,'max_epochs':max_epochs,'patience':patience,'min_improvement':min_improvement,'batch_size':batch_size,'lr':.001};epoch0=0;best=float('inf');best_epoch=0;best_state=None;stale=0;history=[];updates=0;head=path/'HEAD.json'
 if head.exists():
  ptr=json.loads(head.read_text());cp=path/ptr['file']
  if cp.parent!=path or not cp.is_file() or sha(cp)!=ptr['sha256']:raise ValueError('checkpoint marker or hash mismatch')
  state=torch.load(cp,map_location='cpu',weights_only=False)
  if state['spec']!=spec:raise ValueError('incompatible training checkpoint')
  net.load_state_dict(state['model']);opt.load_state_dict(state['optimizer']);torch.set_rng_state(state['torch_rng']);np.random.set_state(state['numpy_rng']);random.setstate(state['python_rng']);epoch0=state['epoch'];best=state['best_loss'];best_epoch=state['best_epoch'];best_state=state['best_state'];stale=state['stale'];history=state['history'];updates=state['updates']
 for epoch in range(epoch0+1,max_epochs+1):
  if stale>=patience:break
  model_for_order='AN' if kind=='gate' else model_id;gen=torch.Generator(device='cpu');gen.manual_seed(seed_for(fold,seed,model_for_order,'order',epoch));order=torch.randperm(len(tr[0]),generator=gen);gradmax=0.;summed=0.;net.train()
  for i in range(0,len(order),batch_size):
   idx=order[i:i+batch_size];opt.zero_grad(set_to_none=True);l=loss(net,tuple(v[idx] for v in tr),kind)
   if not torch.isfinite(l):raise ArithmeticError('nonfinite training loss')
   l.backward();grad=float(torch.sqrt(sum(torch.sum(p.grad*p.grad) for p in net.parameters())));gradmax=max(gradmax,grad);opt.step();updates+=1;summed+=float(l.detach())*len(idx)
  net.eval()
  with torch.no_grad():
   vl=float(loss(net,va,kind));raw=net(va[0]);probs=torch.sigmoid(raw) if kind=='expert' else torch.softmax(raw,dim=1);spread=float(probs.max()-probs.min());saturation=float(((probs<1e-6)|(probs>1-1e-6)).double().mean())
  if not np.isfinite([vl,gradmax,spread,saturation]).all():raise ArithmeticError('nonfinite fit state')
  if vl<best-min_improvement:best=vl;best_epoch=epoch;best_state=copy.deepcopy(net.state_dict());stale=0
  else:stale+=1
  history.append({'epoch':epoch,'train_loss':summed/len(tr[0]),'validation_loss':vl,'gradient_norm_max':gradmax,'probability_spread':spread,'saturation':saturation,'updates':updates})
  state={'spec':spec,'epoch':epoch,'model':net.state_dict(),'optimizer':opt.state_dict(),'best_state':best_state,'best_loss':best,'best_epoch':best_epoch,'stale':stale,'history':history,'updates':updates,'sampler_rng':gen.get_state(),'torch_rng':torch.get_rng_state(),'numpy_rng':np.random.get_state(),'python_rng':random.getstate()};filename=f'epoch_{epoch:03d}.pt';target=path/filename;tmp=path/(filename+'.tmp');torch.save(state,tmp);os.replace(tmp,target);atomic_json(head,{'file':filename,'sha256':sha(target),'epoch':epoch,'fingerprint':fingerprint})
  print('FIT_CHECKPOINT',fold,seed,condition,model_id,'epoch',epoch,'training_loss',summed/len(tr[0]),'validation_loss',vl,'best_epoch',best_epoch,'updates',updates,flush=True)
  if on_epoch is not None:on_epoch({'epoch':epoch,'training_loss':summed/len(tr[0]),'validation_loss':vl,'best_epoch':best_epoch,'updates':updates})
  if interrupt_after==epoch:raise InterruptedError('isolated checkpoint interruption')
 if best_state is None:raise ArithmeticError('no selected model')
 net.load_state_dict(best_state);net.eval();return net,{'best_epoch':best_epoch,'best_loss':best,'final_epoch':len(history),'cap_hit':len(history)==max_epochs,'history':history,'updates':updates}
