"""CPU-only, paired, frozen-head Phase 2 conditional gate fitting primitives."""
from pathlib import Path
import copy, os, random
import numpy as np
import torch
from torch import nn

def make_gate(kind,seed):
    if kind not in ('affine','neural'):raise ValueError('unknown gate architecture')
    torch.manual_seed(int(seed))
    if kind=='affine':return nn.Sequential(nn.Linear(5,1),nn.Sigmoid()).double()
    return nn.Sequential(nn.Linear(5,8),nn.Tanh(),nn.Linear(8,1),nn.Sigmoid()).double()

def _dataset(h,pt,pm,y):
    h=np.asarray(h,dtype=np.float64);pt=np.asarray(pt,dtype=np.float64);pm=np.asarray(pm,dtype=np.float64);y=np.asarray(y,dtype=np.float64)
    if h.ndim!=2 or h.shape[1]!=5 or any(z.shape!=(len(h),) for z in (pt,pm,y)) or not len(h):raise ValueError('invalid shapes or empty block')
    if not np.isfinite(h).all() or not all(np.isfinite(z).all() for z in (pt,pm,y)) or not np.isin(y,[0.,1.]).all() or ((pt<0)|(pt>1)|(pm<0)|(pm>1)).any():raise ValueError('invalid data')
    return tuple(torch.from_numpy(np.ascontiguousarray(z)) for z in (h,pt[:,None],pm[:,None],y[:,None]))

def _loss(gate,data):
    h,pt,pm,y=data;a=gate(h);p=a*pt+(1-a)*pm
    tiny=torch.finfo(p.dtype).eps
    return -torch.mean(y*torch.log(p.clamp(min=tiny))+(1-y)*torch.log1p(-p.clamp(max=1-tiny)))

def _atomic_save(path,obj):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.tmp');torch.save(obj,tmp);os.replace(tmp,p)

def fit_gate(train,validation,kind,seed,*,checkpoint=None,fingerprint=None,max_epochs=300,patience=20,min_improvement=1e-7,batch_size=512,interrupt_after=None,on_epoch=None):
    """Train with one deterministic sampler stream; `fingerprint` is caller-owned.

    Interrupts are injected only after an epoch is durably saved. A caller must
    fingerprint data, hyperparameters and code before enabling resume.
    """
    if checkpoint is not None and not fingerprint:raise ValueError('checkpoint requires an explicit dependency fingerprint')
    if max_epochs<1 or patience<1 or batch_size<1 or min_improvement<0:raise ValueError('invalid training parameters')
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    train=_dataset(*train);val=_dataset(*validation);model=make_gate(kind,seed);optimizer=torch.optim.Adam(model.parameters(),lr=.001)
    sampler=torch.Generator(device='cpu');sampler.manual_seed(int(seed));epoch0=0;best_loss=float('inf');best_epoch=0;best=None;stale=0;history=[]
    spec={'kind':kind,'seed':int(seed),'fingerprint':fingerprint,'max_epochs':max_epochs,'patience':patience,'min_improvement':min_improvement,'batch_size':batch_size,'learning_rate':.001}
    if checkpoint and Path(checkpoint).exists():
        c=torch.load(checkpoint,map_location='cpu',weights_only=False)
        if c['spec']!=spec:raise ValueError('incompatible gate checkpoint')
        model.load_state_dict(c['model']);optimizer.load_state_dict(c['optimizer']);sampler.set_state(c['sampler']);torch.set_rng_state(c['torch_rng']);np.random.set_state(c['numpy_rng']);random.setstate(c['python_rng'])
        epoch0=c['epoch'];best_loss=c['best_loss'];best_epoch=c['best_epoch'];best=c['best'];stale=c['stale'];history=c['history']
    for epoch in range(epoch0+1,max_epochs+1):
        if stale>=patience:break
        model.train();order=torch.randperm(len(train[0]),generator=sampler);grad_max=0.
        for start in range(0,len(order),batch_size):
            idx=order[start:start+batch_size];optimizer.zero_grad(set_to_none=True);loss=_loss(model,tuple(z[idx] for z in train));loss.backward();grad=float(torch.sqrt(sum(torch.sum(p.grad*p.grad) for p in model.parameters())));grad_max=max(grad_max,grad);optimizer.step()
        model.eval()
        with torch.no_grad():tr=float(_loss(model,train));vl=float(_loss(model,val));weights=model(val[0]);sat=float(((weights<1e-6)|(weights>1-1e-6)).double().mean())
        if not np.isfinite(tr) or not np.isfinite(vl):raise ArithmeticError('non-finite gate loss')
        if vl<best_loss-min_improvement:best_loss=vl;best_epoch=epoch;best=copy.deepcopy(model.state_dict());stale=0
        else:stale+=1
        history.append({'epoch':epoch,'train_loss':tr,'validation_loss':vl,'gradient_norm_max':grad_max,'saturated_fraction':sat})
        if checkpoint:
            _atomic_save(checkpoint,{'spec':spec,'epoch':epoch,'model':model.state_dict(),'optimizer':optimizer.state_dict(),'best':best,'best_loss':best_loss,'best_epoch':best_epoch,'stale':stale,'history':history,'sampler':sampler.get_state(),'torch_rng':torch.get_rng_state(),'numpy_rng':np.random.get_state(),'python_rng':random.getstate()})
        if on_epoch is not None:on_epoch(epoch,history[-1])
        if interrupt_after is not None and epoch==interrupt_after:raise InterruptedError('deliberate isolated gate interruption')
    if best is None:raise ArithmeticError('no selected checkpoint')
    model.load_state_dict(best);model.eval()
    return model,{'best_epoch':best_epoch,'best_validation_loss':best_loss,'final_epoch':len(history),'cap_hit':len(history)==max_epochs,'history':history}
