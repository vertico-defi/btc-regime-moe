"""Synthetic-only bounded market and label backend for connected rehearsal."""
import hashlib,json
from datetime import datetime,timezone
from decimal import Decimal
from pathlib import Path
import numpy as np
import parent_audit5c as auth,scope5c
class Parent:
 synthetic_only=True
 def __init__(self,root,guard):
  self.root=Path(root).resolve(strict=True);self.guard=guard
  if not scope5c.fixture(self.root) or guard() is not True:raise ValueError('synthetic-only guarded parent required')
  self.base=self.root/'synthetic_parent';self.current=None;self.grid=None;self._simulator=None
 def _guard(self):
  if self.guard() is not True:raise RuntimeError('lost resource guard')
 def simulator(self):
  self._guard()
  if self._simulator is None:
   import bridge5c
   p=auth.ROOT.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';manifest=p/'CODE_MANIFEST.json'
   if auth.sha(manifest)!='ae927d873d9480b73234b341ecb923d7de882c0339a5ec21367b12e2516d08d5':raise ValueError('simulator manifest mismatch')
   class Proxy:pass
   q=Proxy();q.src=p/'phase4a_runner/src';q.manifest=json.loads(manifest.read_text());q._guard=self._guard;self._simulator=bridge5c.simulator_only(q)
  return self._simulator
 def market(self,fold):
  self._guard()
  if fold not in (1,2,3):raise ValueError('fixture fold')
  if self.current!=fold:
   self.grid=None;path=self.base/'grids'/f'{2022+fold}.bin';meta=json.loads((self.base/'grids'/f'{2022+fold}.json').read_text());stat=path.stat()
   if path.is_symlink() or stat.st_size!=meta['size']:raise ValueError('synthetic grid size')
   with path.open('rb') as f:actual=hashlib.sha256(f.read(meta['materialized_prefix_bytes'])).hexdigest()
   if actual!=meta['prefix_sha256']:raise ValueError('synthetic grid prefix')
   self.grid=np.memmap(path,dtype='<f8',mode='r',shape=(meta['size']//8,));self.current=fold;self.identity=(stat.st_dev,stat.st_ino,stat.st_size,stat.st_mtime_ns,stat.st_ctime_ns)
  year=2022+fold;hashes={f'{year}-{m:02}':hashlib.sha256(f'synthetic-{year}-{m}'.encode()).hexdigest() for m in range(1,13)};return self.grid,self.identity,hashes,self.exact,self.simulator()
 def bounded_market(self,lo,end):
  year=datetime.fromtimestamp(lo/1000,timezone.utc).year;fold=year-2022;grid,identity,_,exact,simulator=self.market(fold)
  if end<=lo or (end-lo)%100 or end>int(datetime(year+1,1,1,tzinfo=timezone.utc).timestamp()*1000):raise ValueError('fixture pilot bound')
  return grid[:(end-lo)//100],identity,exact,simulator
 def exact(self,entry,mark):
  if self.grid is None:raise ValueError('fixture grid missing')
  year=2022+self.current;lo=int(datetime(year,1,1,tzinfo=timezone.utc).timestamp()*1000);a=Decimal(str(float(self.grid[(entry-lo)//100])));b=Decimal(str(float(self.grid[(mark-lo)//100])))
  return 1 if b>=a*Decimal('1.005') else -1 if b<=a*Decimal('.995') else 0
 def labels(self,t,lo,hi,e_start):
  self._guard();t=np.asarray(t)
  if t.dtype!=np.int64 or not lo<hi<=1767225600000 or e_start!=hi or np.any((t<lo)|(t>=hi)):raise ValueError('fixture label boundary')
  ts=t[t+600200<hi];index=((ts-lo)//60000).astype(np.int64);outcome=np.where(index%5==0,0,np.where(index%2==0,1,2)).astype(np.int8)
  return {'timestamp':ts,'outcome':outcome,'observed':np.ones(len(ts),dtype=bool),'prefix_sha256':hashlib.sha256(b'synthetic-only-labels').hexdigest(),'prefix_bytes':0}
 def _label_unchanged(self):self._guard()
