"""Guarded synthetic comparison of new and inherited gate initialization."""
import importlib.util,json,sys
import numpy as np
import torch
import gate_bridge5a as new
from keys5a import Key,KEYS

def run(root,ctx):
 if ctx.guard() is not True:raise RuntimeError('gate check requires guarded worker')
 parent=root.parent/'gate_hierarchical_moe_phase4b_20261225T084552Z/phase4b_runner/src'
 sys.path.insert(0,str(parent))
 try:
  spec=importlib.util.spec_from_file_location('reference_gate4b',parent/'gate_bridge.py');ref=importlib.util.module_from_spec(spec);sys.modules[spec.name]=ref;spec.loader.exec_module(ref)
  from cross_keys import Key as PriorKey
  rng=np.random.default_rng(42);shared=rng.normal(size=(31,13));q=rng.dirichlet(np.ones(6),size=31);z=rng.normal(size=(31,4));y=rng.integers(0,2,size=(31,1)).astype(float);results=[]
  for arm in ('A','N'):
   k=Key(1,42,42,'X1H',arm);old=PriorKey(1,42,42,'X1',arm)
   if k.inherited or not Key(1,42,43,'X1',arm).inherited:raise AssertionError('Phase 5A inheritance rule')
   a=new.initial_gate(k);b=ref.initial_gate(old)
   h=torch.from_numpy(shared);hh=torch.from_numpy(np.column_stack((shared,q)));zz=torch.from_numpy(z);yy=torch.from_numpy(y)
   wa=torch.softmax(a(hh),dim=1);wb=torch.softmax(b(h),dim=1)
   if not torch.allclose(wa,wb,atol=1e-12,rtol=0) or not torch.allclose(wa,torch.full_like(wa,.25),atol=0,rtol=0):raise AssertionError('initial weights')
   la=new._loss(a,hh,yy,zz);lb=ref._loss(b,h,yy,zz);la.backward();lb.backward()
   if abs(la.item()-lb.item())>1e-12:raise AssertionError('initial loss')
   for (name,pa),(name2,pb) in zip(a.named_parameters(),b.named_parameters()):
    if name!=name2:raise AssertionError('parameter mapping')
    ga=pa.grad[:,:13] if name=='0.weight' else pa.grad
    if not torch.allclose(ga,pb.grad,atol=1e-12,rtol=0):raise AssertionError('shared gradient '+name)
   for epoch in (0,1,2,300):
    if new.seed(k,epoch)!=ref.seed(old,epoch):raise AssertionError('epoch seed')
   results.append({'arm':arm,'loss_abs_difference':abs(la.item()-lb.item()),'max_weight_difference':float(torch.max(torch.abs(wa-wb)).item())})
  if sum(k.inherited for k in KEYS)!=54 or sum(not k.inherited for k in KEYS)!=54:raise AssertionError('registry count')
  result={'status':'pass_synthetic_gate_initialization','cases':results,'limitations':'not fitted, no real data, connected rehearsal still required'}
  path=root/'receipts/gate_initialization_fixture.json';payload=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
  if path.exists() and path.read_bytes()!=payload:raise ValueError('existing gate fixture receipt mismatch')
  if not path.exists():path.write_bytes(payload)
  print(json.dumps(result,sort_keys=True),flush=True)
 finally:sys.path.remove(str(parent))
