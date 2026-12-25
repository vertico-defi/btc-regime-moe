"""Synthetic-only predecessor adapter for the scheduler-driven rehearsal.

Generated inputs are isolated under the fixture root. This adapter does not
open live observations, market files, or previous experiment data. Authenticated
parent code is used solely as a numerical simulator/calibrator. Never construct
this object for production and never export fixture artifacts as research data.
"""
import hashlib,importlib,importlib.util,json,stat,sys,zipfile
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import torch
from input_bridge import Slice,Evaluation
from receipt4b import _scope

EXPECTED='ae927d873d9480b73234b341ecb923d7de882c0339a5ec21367b12e2516d08d5'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(values):
 h=hashlib.sha256()
 for a in values:
  a=np.ascontiguousarray(a);h.update(str(a.dtype).encode());h.update(json.dumps(a.shape).encode());h.update(memoryview(a).cast('B'))
 return h.hexdigest()
def ms(y,m=1):return int(datetime(y,m,1,tzinfo=timezone.utc).timestamp()*1000)

class FixtureParent:
 """Parent-compatible source for valid, synthetic input and idle accounts."""
 def __init__(self,root,guard):
  self.root=Path(root).resolve(strict=True)
  run=(Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase4b_20261225T084552Z').resolve(strict=True)
  if run/'tmp' not in self.root.parents or _scope(self.root)!='synthetic' or not callable(guard) or guard() is not True:raise RuntimeError('isolated fixture and verified guard required')
  # Authenticate parent code only; synthetic data remain wholly under fixture.
  self.source=run.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z/phase4a_runner/src'
  parent=self.source.parents[1];m=parent/'CODE_MANIFEST.json'
  if sha(m)!=EXPECTED:raise ValueError('parent source inventory changed')
  manifest=json.loads(m.read_text())
  for name in ('phase1_models_ref4a.py','forecast_scoring4a.py','replay4a.py','replay3d.py','simulator.py'):
   if sha(self.source/name)!=manifest['src/'+name]:raise ValueError('changed synthetic replay source '+name)
  sys.path.insert(0,str(self.source))
  try:
   modules={name:importlib.import_module(name) for name in ('phase1_models_ref4a','forecast_scoring4a','simulator','replay3d','replay4a')}
   for name,module in modules.items():
    if Path(module.__file__).resolve()!=self.source/(name+'.py'):raise ValueError('unexpected synthetic source import '+name)
   self.calibrate=modules['phase1_models_ref4a'].calibrate;self.scorer=modules['forecast_scoring4a'].score;self.replay=modules['replay4a'].account
  finally:sys.path.remove(str(self.source))
  self.guard=guard;self.parent=self.root/'synthetic_parent'
  self.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 def _guard(self):
  if self.guard() is not True:raise RuntimeError('fixture guard lost')
 def _path(self,k):
  p=self.root/'inputs'/('fold%d_e%d.npz'%(k.fold,k.e))
  if p.resolve()!=p or p.is_symlink() or self.root not in p.parents:raise ValueError('unsafe synthetic input path')
  return p
 def _make(self,k):
  self._guard();p=self._path(k);p.parent.mkdir(parents=True,mode=0o700,exist_ok=True)
  if p.exists():
   if not p.is_file() or p.stat().st_size>1048576:raise ValueError('unsafe synthetic input file')
   return
  # Two classes and inverted validation signal induce early stopping without
  # reducing the registered 300 epoch / 20 patience budgets.
  n=8;y=np.arange(n,dtype='float64')%2;z=np.zeros((n,4),dtype='float64');z[:,0]=2*y-1
  with torch.no_grad():P=torch.sigmoid(torch.from_numpy(z)).numpy()
  H=np.ones((n,21),dtype='float64');X=np.ones((n,17),dtype='float64')
  arrays={'X':X,'H':H,'z':z,'P':P,'y':y,
          'fit_t':ms(k.year-1,8)+np.arange(n,dtype='i8')*60000,
          'val_t':ms(k.year-1,10)+24*86400000+np.arange(n,dtype='i8')*60000,
          'C_t':ms(k.year-1,11)+np.arange(n,dtype='i8')*60000,
          'E_t':ms(k.year)+np.arange(20,dtype='i8')*60000,
          'E_X':np.ones((20,17),dtype='float64'),'E_H':np.ones((20,21),dtype='float64'),
          'E_z':np.full((20,4),np.log(4.),dtype='float64'),
          'E_b':np.r_[np.float64(.3),np.full(19,.1,dtype='float64')],
          'E_y':(np.arange(20)%2+1).astype('i1'),'E_observed':np.ones(20,bool)}
  with torch.no_grad():arrays['E_P']=torch.sigmoid(torch.from_numpy(arrays['E_z'])).numpy()
  tmp=p.with_suffix('.tmp')
  with tmp.open('xb') as f:np.savez_compressed(f,**arrays);f.flush()
  tmp.rename(p)
 def _load(self,k):
  self._make(k);p=self._path(k)
  expected={'X':((8,17),'float64'),'H':((8,21),'float64'),'z':((8,4),'float64'),'P':((8,4),'float64'),'y':((8,),'float64'),
            'fit_t':((8,),'int64'),'val_t':((8,),'int64'),'C_t':((8,),'int64'),'E_t':((20,),'int64'),
            'E_X':((20,17),'float64'),'E_H':((20,21),'float64'),'E_z':((20,4),'float64'),'E_P':((20,4),'float64'),
            'E_b':((20,),'float64'),'E_y':((20,),'int8'),'E_observed':((20,),'bool')}
  with zipfile.ZipFile(p) as z:
   entries=z.infolist();names=[x.filename for x in entries]
   if len(names)!=len(set(names)) or set(names)!={n+'.npy' for n in expected} or z.testzip() is not None or any(x.file_size>65536 or stat.S_ISLNK(x.external_attr>>16) for x in entries):raise ValueError('unsafe synthetic npz inventory')
  with np.load(p,allow_pickle=False) as z:
   data={name:z[name].copy() for name in z.files}
  for name,(shape,dtype) in expected.items():
   a=data[name]
   if a.shape!=shape or a.dtype!=np.dtype(dtype) or not np.isfinite(a).all():raise ValueError('invalid synthetic input '+name)
  if any(np.any(np.diff(data[x])<=0) for x in ('fit_t','val_t','C_t','E_t')) or not np.isin(data['E_y'],[1,2]).all():raise ValueError('invalid synthetic clock or labels')
  return data
 def training(self,k):
  self._guard();d=self._load(k);width=13 if k.condition=='X1' else 21
  H=d['H'][:,:width];out={}
  for tag,tn in (('B_fit','fit_t'),('B_validation','val_t'),('C','C_t')):
   z=d['z'].copy();P=d['P'].copy()
   if tag=='B_validation':
    z[:,0]*=-1
    with torch.no_grad():P=torch.sigmoid(torch.from_numpy(z)).numpy()
   out[tag]=Slice(d[tn],d['X'],H,z,P,d['y'])
  base={'scope':'synthetic-only','fold':k.fold,'upstream_seed':k.e,'synthetic_input_sha256':sha(self._path(k))}
  token=hashlib.sha256(json.dumps(base,sort_keys=True,separators=(',',':')).encode()).hexdigest()
  return out,token,base
 def verify_bundle(self,k,base):
  self._guard()
  if base!={'scope':'synthetic-only','fold':k.fold,'upstream_seed':k.e,'synthetic_input_sha256':sha(self._path(k))}:raise ValueError('synthetic upstream changed')
  return True
 def evaluation(self,k):
  self._guard();d=self._load(k);width=13 if k.condition=='X1' else 21
  w=np.full((20,4),.25,dtype='float64');p=np.sum(w*d['E_P'],axis=1)
  return Evaluation(d['E_t'],d['E_X'],d['E_H'][:,:width],d['E_z'],d['E_P'],d['E_b'],w,p)
 def market(self,fold):
  self._guard();lo=ms(2022+fold);end=ms(2023+fold);q=np.broadcast_to(np.float64(100.),((end-lo)//100,))
  ident=(0,0,(end-lo)//100*8,0,0);hashes={f'{2022+fold}-{m:02}':hashlib.sha256(f'synthetic:{fold}:{m}:100'.encode()).hexdigest() for m in range(1,13)}
  def no_decimal(*args):raise AssertionError('constant synthetic prices do not cross barriers')
  return q,ident,hashes,no_decimal,self.replay

 def pin(self,key,kind):
  self._guard()
  if kind!='forecasts':raise ValueError('unsupported synthetic pin')
  p=self.parent/'forecasts'/key.upstream/'COMMIT.json'
  if not p.is_file():raise ValueError('synthetic forecast not prepared')
  return sha(p)
 def prepare_diagonal(self,k):
  """Use actual 4A replay and independent adapter for a synthetic baseline."""
  self._guard()
  if not k.inherited:raise ValueError('inherited synthetic key required')
  import replay_bridge
  E=self.evaluation(k);q,ident,hashes,exact,account=self.market(k.fold)
  folder=self.parent/'cells'/k.upstream/'accounts'/k.policy.replace('|','_')
  target=folder/'account.npz'
  if folder.resolve()!=folder or target.is_symlink() or target.resolve()!=target:raise ValueError('unsafe synthetic account path')
  folder.mkdir(mode=0o700,parents=True,exist_ok=True)
  if target.exists():
   with np.load(target,allow_pickle=False) as z:out={n:z[n].copy() for n in z.files}
  else:
   lo,end=replay_bridge._bounds(k,None)[::2]
   out=account(E.t,E.b,E.p_ref,np.ones(len(E.t),bool),.20,'p20',lo,end,q,exact,k.arm,guard_end=end)
   if 'terminal' in out:out={n:out[n] for n in replay_bridge.FIELDS}
   replay_bridge.validate(k,E.t,E.b,E.p_ref,q,exact,out)
   with target.open('xb') as f:np.savez_compressed(f,**out);f.flush()
  replay_bridge.validate(k,E.t,E.b,E.p_ref,q,exact,out)
  account_commit=folder/'COMMIT.json';account_payload={'status':'pass_synthetic_inherited','scope':'synthetic-only','key':k.name,'sha256':sha(target)}
  if account_commit.is_symlink() or account_commit.resolve()!=account_commit:raise ValueError('unsafe synthetic account commit')
  if account_commit.exists():
   if json.loads(account_commit.read_text())!=account_payload:raise ValueError('synthetic inherited commit changed')
  else:account_commit.write_text(json.dumps(account_payload,sort_keys=True)+'\n')
  forecast=self.parent/'forecasts'/k.upstream/'COMMIT.json';forecast.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
  payload={'scope':'synthetic-only','upstream':k.upstream,'source_sha256':sha(self._path(k))}
  if forecast.is_symlink() or forecast.resolve()!=forecast:raise ValueError('unsafe synthetic forecast commit')
  if forecast.exists():
   if json.loads(forecast.read_text())!=payload:raise ValueError('synthetic forecast changed')
  else:forecast.write_text(json.dumps(payload,sort_keys=True)+'\n')
  return {'path':str(target.relative_to(self.root)),'sha256':sha(target),'account_commit_sha256':sha(account_commit),'forecast_commit_sha256':sha(forecast)}
