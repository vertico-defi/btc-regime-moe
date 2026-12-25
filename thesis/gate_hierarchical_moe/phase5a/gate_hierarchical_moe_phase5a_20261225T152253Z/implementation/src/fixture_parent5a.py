"""Synthetic parent data and sparse synthetic grids for connected rehearsal."""
import hashlib,importlib,json,sys
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import torch
import hmmfit5a,receipt5a,replay_bridge5a

def ms(y,m=1):return int(datetime(y,m,1,tzinfo=timezone.utc).timestamp()*1000)
def digest(*arrays):return hmmfit5a.array_sha(*arrays)

class FixtureParent:
 def __init__(self,root,guard):
  self.root=Path(root).resolve(strict=True);production=Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase5a_20261225T152253Z'
  if production/'tmp' not in self.root.parents or receipt5a._scope(self.root)!='synthetic' or guard() is not True:raise ValueError('isolated guarded synthetic fixture required')
  self.guard=guard;self.parent=self.root/'synthetic_parent';self.parent.mkdir(mode=0o700,parents=True,exist_ok=True);self.src=production.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z/phase4a_runner/src';parent=self.src.parents[1];manifest=parent/'CODE_MANIFEST.json'
  if hmmfit5a.sha(manifest)!='ae927d873d9480b73234b341ecb923d7de882c0339a5ec21367b12e2516d08d5':raise ValueError('reference code manifest changed')
  m=json.loads(manifest.read_text())
  for name in ('phase1_models_ref4a.py','forecast_scoring4a.py','replay4a.py','replay3d.py','simulator.py'):
   if hmmfit5a.sha(self.src/name)!=m['src/'+name]:raise ValueError('reference fixture code changed')
  sys.path.insert(0,str(self.src))
  try:
   modules={n:importlib.import_module(n) for n in ('phase1_models_ref4a','forecast_scoring4a','replay4a','replay3d','simulator')}
   if any(Path(modules[n].__file__).resolve()!=self.src/(n+'.py') for n in modules):raise ValueError('incorrect fixture code import')
   self.calibrate=modules['phase1_models_ref4a'].calibrate;self.scorer=modules['forecast_scoring4a'].score;self.replay=modules['replay4a'].account
  finally:sys.path.remove(str(self.src))
  self._grids={}
 def _guard(self):
  if self.guard() is not True:raise RuntimeError('fixture guard lost')
 def _path(self,k):return self.root/'inputs'/f'fold{k.fold}_e{k.e}.npz'
 def _make(self,k):
  self._guard();p=self._path(k);p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
  if p.exists():return
  n=8;y=np.arange(n,dtype='float64')%2;z=np.zeros((n,4),dtype='float64');z[:,0]=2*y-1
  with torch.no_grad():P=torch.sigmoid(torch.from_numpy(z)).numpy()
  H=np.ones((n,13),dtype='float64');X=np.ones((n,17),dtype='float64');et=ms(k.year)+np.arange(20,dtype=np.int64)*60000
  arrays={'X':X,'H':H,'z':z,'P':P,'y':y,'fit_t':ms(k.year-1,8)+np.arange(n,dtype=np.int64)*60000,'val_t':ms(k.year-1,10)+24*86400000+np.arange(n,dtype=np.int64)*60000,'C_t':ms(k.year-1,11)+np.arange(n,dtype=np.int64)*60000,'E_t':et,'E_X':np.ones((20,17),dtype='float64'),'E_H':np.ones((20,13),dtype='float64'),'E_z':np.full((20,4),np.log(4.),dtype='float64'),'E_b':np.r_[np.float64(.3),np.full(19,.1,dtype='float64')],'E_y':(np.arange(20)%2+1).astype('i1'),'E_observed':np.ones(20,bool)}
  with torch.no_grad():arrays['E_P']=torch.sigmoid(torch.from_numpy(arrays['E_z'])).numpy()
  with p.open('xb') as f:np.savez_compressed(f,**arrays);f.flush()
 def _load(self,k):
  self._make(k);p=self._path(k)
  with np.load(p,allow_pickle=False) as z:d={n:z[n].copy() for n in z.files}
  if any(not np.isfinite(a).all() for a in d.values()) or d['H'].shape!=(8,13) or d['E_H'].shape!=(20,13) or d['E_t'].dtype!=np.int64:raise ValueError('synthetic source schema')
  return d
 def training(self,k):
  self._guard();from input_bridge import Slice
  d=self._load(k);out={}
  for tag,tn in (('B_fit','fit_t'),('B_validation','val_t'),('C','C_t')):
   z=d['z'].copy();P=d['P'].copy()
   if tag=='B_validation':
    z[:,0]*=-1
    with torch.no_grad():P=torch.sigmoid(torch.from_numpy(z)).numpy()
   out[tag]=Slice(d[tn],d['X'],d['H'],z,P,d['y'])
  base={'scope':'synthetic-only','fold':k.fold,'upstream_seed':k.e,'synthetic_input_sha256':hmmfit5a.sha(self._path(k))};token=hashlib.sha256(json.dumps(base,sort_keys=True,separators=(',',':')).encode()).hexdigest();return out,token,base
 def verify_bundle(self,k,base):
  self._guard()
  if base!={'scope':'synthetic-only','fold':k.fold,'upstream_seed':k.e,'synthetic_input_sha256':hmmfit5a.sha(self._path(k))}:raise ValueError('synthetic upstream changed')
  return True
 def evaluation(self,k):
  self._guard();from input_bridge import Evaluation
  d=self._load(k);w=np.full((20,4),.25);p=np.sum(w*d['E_P'],axis=1);return Evaluation(d['E_t'],d['E_X'],d['E_H'],d['E_z'],d['E_P'],d['E_b'],w,p)
 def market(self,fold):
  self._guard()
  if fold not in (1,2,3):raise ValueError('invalid synthetic fold')
  if fold not in self._grids:
   lo=ms(2022+fold);end=ms(2023+fold);path=self.root/'inputs'/f'grid_fold{fold}.bin';path.parent.mkdir(mode=0o700,parents=True,exist_ok=True);count=(end-lo)//100
   if path.exists():raise ValueError('unexpected synthetic grid remnant')
   with path.open('xb') as f:f.truncate(count*8)
   grid=np.memmap(path,dtype='<f8',mode='r+',shape=(count,));grid[:30*600+2]=100.
   for i in range(20):grid[i*600+2:i*600+4]=100.6 if i%2==0 else 99.4
   grid[::864000]=100.;grid.flush();self._grids[fold]=(path,grid)
  path,grid=self._grids[fold];st=path.stat();ident=(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns);hashes={f'{2022+fold}-{m:02}':hashlib.sha256(f'synthetic:{fold}:{m}'.encode()).hexdigest() for m in range(1,13)}
  def exact(*args):raise AssertionError('fixture prices are not near a barrier')
  return grid,ident,hashes,exact,self.replay
 def _label_unchanged(self):self._guard()
 def labels(self,t,lo,end,e_start):
  self._guard()
  if not (lo<end<=1767225600000 and e_start==end):raise ValueError('fixture label boundary')
  t=np.asarray(t);n=len(t);y=(np.arange(n)%2+1).astype('i1');obs=np.ones(n,bool);take=(t>=lo)&(t+600200<end)
  return {'timestamp':t[take],'outcome':y[take],'observed':obs[take],'prefix_sha256':hashlib.sha256(y.tobytes()+obs.tobytes()).hexdigest(),'prefix_bytes':int(y.nbytes+obs.nbytes)}
 def prepare_control(self,k):
  self._guard()
  if not k.inherited:raise ValueError('fixture control must be X1')
  pk=__import__('cross_keys').Key(k.fold,k.e,k.e,'X1',k.arm);E=self.evaluation(pk);grid,ident,hashes,exact,account=self.market(k.fold);lo=ms(k.year);end=ms(k.year+1)
  out=account(E.t,E.b,E.p_ref,np.ones(len(E.t),bool),.20,'p20',lo,end,grid,exact,k.arm,guard_end=end)
  if 'terminal' in out:out={n:out[n] for n in replay_bridge5a.FIELDS}
  replay_bridge5a.validate(k,E.t,E.b,E.p_ref,grid,exact,out)
  folder=self.parent/'accounts'/k.name;folder.mkdir(mode=0o700,parents=True,exist_ok=True);path=folder/'account.npz'
  if path.exists():
   with np.load(path,allow_pickle=False) as z:replay_bridge5a.compare_recovery(out,{n:z[n] for n in z.files})
  else:
   with path.open('xb') as f:np.savez_compressed(f,**out);f.flush()
  marker=folder/'COMMIT.json';item={'status':'pass_synthetic_inherited','scope':'synthetic-only','key':k.name,'sha256':hmmfit5a.sha(path)};hmmfit5a._write_once(marker,(json.dumps(item,sort_keys=True)+'\n').encode())
  forecast=self.parent/'forecasts'/k.name;forecast.mkdir(mode=0o700,parents=True,exist_ok=True);fp=forecast/'forecast.npz'
  if not fp.exists():
   with fp.open('xb') as f:np.savez_compressed(f,timestamp=E.t,B=E.b,weights=E.w_ref,p=E.p_ref);f.flush()
  fm=forecast/'COMMIT.json';hmmfit5a._write_once(fm,(json.dumps({'status':'pass_synthetic_forecast','key':k.name,'sha256':hmmfit5a.sha(fp)},sort_keys=True)+'\n').encode())
  return {'account':str(path.relative_to(self.root)),'account_sha256':hmmfit5a.sha(path),'account_commit_sha256':hmmfit5a.sha(marker),'forecast':str(fp.relative_to(self.root)),'forecast_sha256':hmmfit5a.sha(fp),'forecast_commit_sha256':hmmfit5a.sha(fm)}
