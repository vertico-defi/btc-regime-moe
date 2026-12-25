"""Authenticated read-only access to the frozen predecessor inputs."""
import hashlib,importlib.util,json,sys,importlib,gc
from pathlib import Path
import numpy as np
import gate_bridge,input_bridge,kernels4b

D='4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37'
M='ae927d873d9480b73234b341ecb923d7de882c0339a5ec21367b12e2516d08d5'
S='22d7f120d46affa5bc3974d34709fa374d1f5cf8e4cfc15ab6364fa6c23fbda0'
P3='c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8'
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def _module(path,name):
 spec=importlib.util.spec_from_file_location(name,path);obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj);return obj
class Parent:
 def __init__(self,root,guard):
  self.root=Path(root).resolve(strict=True);self.parent=self.root.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';self.root3=self.root.parent/'gate_hierarchical_moe_phase3a_20261221T222741Z';self.src=self.parent/'phase4a_runner/src';self.guard=guard;self.cached=None;self.grid_cache=None;self.market_modules=None
  self._guard()
  for p,w in ((self.parent/'DESIGN_FROZEN.json',D),(self.parent/'CODE_MANIFEST.json',M),(self.parent/'SCIENCE_COMPLETE.json',S),(self.root3/'CONFIG_FROZEN.json',P3)):
   if sha(p)!=w:raise ValueError('predecessor pin '+p.name)
  self.science=json.loads((self.parent/'SCIENCE_COMPLETE.json').read_text());self.manifest=json.loads((self.parent/'CODE_MANIFEST.json').read_text())
  if self.science.get('status')!='pass' or self.science.get('design_sha256')!=D:raise ValueError('predecessor scientific receipt')
  for n in ('training_labels4a.py','phase1_models_ref4a.py','inputs4a.py','grid4a.py','decimal4a.py','replay4a.py','replay3d.py','simulator.py'):
   if sha(self.src/n)!=self.manifest['src/'+n]:raise ValueError('changed predecessor source '+n)
  # Parent training_labels imports a read-only inputs module. No parent scheduler or writer is imported.
  sys.path.insert(0,str(self.src))
  try:
   self.labels=_module(self.src/'training_labels4a.py','phase4b_parent_labels').training_labels
   imported=sys.modules.get('inputs4a')
   if imported is None or Path(imported.__file__).resolve()!=self.src/'inputs4a.py':raise ValueError('unexpected parent inputs module')
   self.calibrate=_module(self.src/'phase1_models_ref4a.py','phase4b_parent_calibrate').calibrate
  finally:sys.path.remove(str(self.src))
  sup=self.parent/'supervised_support.json'
  if sha(sup)!=self.science['files']['supervised_support.json']:raise ValueError('support receipt')
  self.support=json.loads(sup.read_text());self.label_path=self.root.parent/'gate_hierarchical_moe/data/phase0_corrected.csv'
  q=self.label_path.stat();self.label_identity=(q.st_dev,q.st_ino,q.st_size,q.st_mtime_ns,q.st_ctime_ns)
 def _guard(self):
  if not callable(self.guard) or self.guard() is not True:raise RuntimeError('verified guard required')
 def pin(self,key,kind):
  self._guard();rel=f'{kind}/{key.upstream}/COMMIT.json';pin=self.science['files'][rel]
  if sha(self.parent/rel)!=pin:raise ValueError('upstream commit '+rel)
  return pin
 def training(self,key):
  self._guard();self._label_unchanged()
  if self.cached and self.cached[0]==key:
   self.verify_bundle(key,self.cached[3]);return self.cached[1:]
  pin=self.pin(key,'forecasts');observed={}
  def reader(*args):
   x=self.labels(*args);observed.update(prefix_sha256=x['prefix_sha256'],prefix_bytes=x['prefix_bytes']);return x
  tr=input_bridge.load_training(self.parent,key,forecast_commit_sha256=pin,labels_reader=reader)
  support=self.support['records'][key.fold-1]
  if observed['prefix_sha256']!=support['prefix_sha256'] or observed['prefix_bytes']!=support['prefix_bytes']:raise ValueError('bounded training label prefix mismatch')
  _,_,receipt,_=input_bridge._header(self.parent,key,pin);spec=receipt['spec'];refs={}
  for i in range(1,5):
   path=self.parent/'models'/key.upstream/'X1'/f'E{i}';m=json.loads((path/'COMMIT.json').read_text())
   if sha(path/'COMMIT.json')!=spec['model_commits'][f'X1|E{i}'] or sha(path/'selected.npz')!=m['selected_sha256'] or m['status']!='selected':raise ValueError('B1 expert selection')
   refs[f'E{i}']={'commit':sha(path/'COMMIT.json'),'selected':m['selected_sha256']}
  stream=self.parent/'models'/key.upstream/'streams/B1';sm=json.loads((stream/'COMMIT.json').read_text())
  if sha(stream/'COMMIT.json')!=spec['expert_stream_commits']['B1'] or sha(stream/'BC.npz')!=sm['sha256']:raise ValueError('B1 stream')
  data={name:gate_bridge._digest(part.t,part.X,part.z,part.P,part.y) for name,part in tr.items()}
  base={'parent_design':D,'fold':key.fold,'upstream_seed':key.e,'forecast_commit':pin,'scaler':spec['scaler_sha256'],'B1_experts':refs,'B1_stream':sm['sha256'],'B1_stream_commit':sha(stream/'COMMIT.json'),'label_prefix':observed,'slices':data}
  digest=hashlib.sha256(json.dumps(base,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
  self._label_unchanged();self.cached=(key,tr,digest,base);return tr,digest,base
 def _label_unchanged(self):
  q=self.label_path.stat()
  if (q.st_dev,q.st_ino,q.st_size,q.st_mtime_ns,q.st_ctime_ns)!=self.label_identity:raise ValueError('bounded label source identity changed')
 def verify_bundle(self,key,base):
  """Re-authenticate the frozen upstream files before and after each gate fit."""
  self._guard();self._label_unchanged()
  if (base['parent_design'],base['fold'],base['upstream_seed'])!=(D,key.fold,key.e) or self.pin(key,'forecasts')!=base['forecast_commit']:raise ValueError('upstream bundle key')
  for n,ref in base['B1_experts'].items():
   p=self.parent/'models'/key.upstream/'X1'/n
   if sha(p/'COMMIT.json')!=ref['commit'] or sha(p/'selected.npz')!=ref['selected']:raise ValueError('frozen expert changed '+n)
  p=self.parent/'models'/key.upstream/'streams/B1'
  if sha(p/'COMMIT.json')!=base['B1_stream_commit'] or sha(p/'BC.npz')!=base['B1_stream']:raise ValueError('frozen B1 stream changed')
  if sha(self.parent/'models'/f'fold{key.fold}_scalers.json')!=base['scaler']:raise ValueError('frozen scaler changed')
  return True
 def evaluation(self,key):
  self._guard();pin=self.pin(key,'forecasts')
  return input_bridge.load_evaluation(self.parent,key,forecast_commit_sha256=pin,root3a=self.root3)

 def market(self,fold):
  """One verified, physically bounded annual midpoint grid at a time."""
  self._guard()
  if fold not in (1,2,3):raise ValueError('unregistered grid fold')
  if self.market_modules is None:
   sys.path.insert(0,str(self.src))
   try:
    mods={name:importlib.import_module(name) for name in ('grid4a','decimal4a','simulator','replay3d','replay4a')}
    for name,module in mods.items():
     path=self.src/(name+'.py')
     if Path(module.__file__).resolve()!=path or sha(path)!=self.manifest['src/'+name+'.py']:raise ValueError('wrong replay module '+name)
    self.market_modules=(mods['grid4a'].Grid(),mods['decimal4a'].DecimalMidpoint(),mods['replay4a'].account)
   finally:sys.path.remove(str(self.src))
  if self.grid_cache is None or self.grid_cache[0]!=fold:
   self.grid_cache=None;gc.collect()
   g,dec,account=self.market_modules;year=2022+fold;lo=input_bridge._ms(year);hi=input_bridge._ms(year+1)
   data=g.read(lo,hi);identity=g._identity();hashes={f'{year}-{i:02}':g.months[f'{year}-{i:02}']['sha256'] for i in range(1,13)}
   self.grid_cache=(fold,data,identity,hashes,dec.direction,account)
  if self.market_modules[0]._identity()!=self.grid_cache[2]:raise ValueError('bounded midpoint source identity changed')
  return self.grid_cache[1:]
