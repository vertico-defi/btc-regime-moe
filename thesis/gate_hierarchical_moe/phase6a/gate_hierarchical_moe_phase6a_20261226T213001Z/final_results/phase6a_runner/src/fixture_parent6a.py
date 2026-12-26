"""Synthetic-only predecessor provider; market values are deterministic constants."""
import hashlib,importlib,json,sys
from datetime import datetime,timezone
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import scope6a
ROOT=Path(__file__).resolve().parents[2];B=scope6a.parent5b(ROOT);STOP=1767225600000

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
class Upstream:
 def __init__(self,fold,e,g,feature,arm):
  if fold not in (1,2,3) or e not in (42,43,44) or g!=e or feature!='X1' or arm!='A':raise ValueError('synthetic upstream key')
  self.fold,self.e,self.g,self.feature,self.arm=fold,e,g,feature,arm
 @property
 def name(self):return f'fold{self.fold}_e{self.e}'
class Parent:
 synthetic_only=True
 def __init__(self,root,guard):
  self.root=Path(root).resolve(strict=True);self.guard=guard;self.grid_cache=None;self._account=None
  if self.root!=ROOT or not scope6a.fixture(ROOT) or guard() is not True:raise ValueError('invalid synthetic parent scope')
 def _guard(self):
  if self.guard() is not True:raise RuntimeError('lost resource guard')
 def pin(self,key,kind):
  self._guard()
  if kind!='forecasts':raise ValueError('synthetic pin role')
  return sha(self.root/'synthetic_upstream'/key.name/'COMMIT.json')
 def evaluation(self,key):
  self._guard();folder=B/'forecasts'/key.name;commit=json.loads((folder/'COMMIT.json').read_text());path=folder/'arrays.npz'
  if commit['arrays_sha256']!=sha(path) or commit['binding_sha256']!=sha(folder/'binding.json'):raise ValueError('synthetic forecast commitment')
  with np.load(path,allow_pickle=False) as z:t=z['timestamp'];b=z['breakout']
  if t.dtype!=np.int64 or np.any(t>=STOP) or np.any(np.diff(t)<=0) or not np.isfinite(b).all():raise ValueError('synthetic forecast clock')
  return SimpleNamespace(t=t,b=b)
 def labels(self,t,lo,end,guard_end):
  self._guard()
  if end>STOP or guard_end>end or lo>=end:raise ValueError('synthetic label boundary')
  year=datetime.fromtimestamp(lo/1000,timezone.utc).year;fold=year-2022;file=self.root/'synthetic_labels'/f'fold{fold}.npz';marker=json.loads(file.with_suffix('.json').read_text())
  if marker.get('scope')!='synthetic_only' or marker.get('sha256')!=sha(file):raise ValueError('synthetic labels commitment')
  with np.load(file,allow_pickle=False) as z:ts=z['timestamp'];observed=z['observed'];outcome=z['outcome']
  mask=t+600200<end
  if not np.array_equal(ts,t[mask]):raise ValueError('synthetic label clock')
  return {'timestamp':ts,'observed':observed,'outcome':outcome}
 def _label_unchanged(self):self._guard()
 def simulator(self):
  self._guard()
  if self._account is not None:return self._account
  A=scope6a.production_root(ROOT).parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';src=A/'phase4a_runner/src';manifest=A/'CODE_MANIFEST.json'
  if sha(manifest)!='ae927d873d9480b73234b341ecb923d7de882c0339a5ec21367b12e2516d08d5':raise ValueError('real simulator manifest')
  m=json.loads(manifest.read_text())
  for name in ('simulator','replay3d','replay4a'):
   if sha(src/(name+'.py'))!=m['src/'+name+'.py']:raise ValueError('simulator source '+name)
  sys.path.insert(0,str(src))
  try:
   modules={name:importlib.import_module(name) for name in ('simulator','replay3d','replay4a')}
   for name,mod in modules.items():
    if Path(mod.__file__).resolve()!=src/(name+'.py'):raise ValueError('synthetic simulator origin')
   self._account=modules['replay4a'].account
  finally:sys.path.remove(str(src))
  return self._account
 def market(self,fold):
  self._guard()
  if fold not in (1,2,3):raise ValueError('synthetic fold')
  y=2022+fold;lo=int(datetime(y,1,1,tzinfo=timezone.utc).timestamp()*1000);end=int(datetime(y+1,1,1,tzinfo=timezone.utc).timestamp()*1000);grid=np.broadcast_to(np.array([100.],dtype=np.float64),((end-lo)//100,));identity=('synthetic_constant_100',fold,len(grid));hashes={f'{y}-{m:02}':hashlib.sha256(f'synthetic:{y}-{m:02}:100'.encode()).hexdigest() for m in range(1,13)}
  return grid,identity,hashes,lambda a,b:0,self.simulator()
 def bounded_market(self,lo,end):
  self._guard()
  if lo>=end or end>STOP or (end-lo)%100:raise ValueError('synthetic pilot boundary')
  grid=np.broadcast_to(np.array([100.],dtype=np.float64),((end-lo)//100,));return grid,('synthetic_pilot',lo,end),lambda a,b:0,self.simulator()
