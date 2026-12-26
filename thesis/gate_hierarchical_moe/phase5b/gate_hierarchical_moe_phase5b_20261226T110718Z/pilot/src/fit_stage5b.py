"""Restartable fold-local expert, allocation and scoring-calibration units."""
import hashlib,importlib.util,json,sys
from pathlib import Path
import numpy as np
import models5b,training5b,store5b,streams5b

def digest(x):return hashlib.sha256(store5b.encode(x)).hexdigest()
def bytes_sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class FitStages:
 def __init__(self,root,guard):
  self.root=Path(root).absolute();self.guard=guard;self.cache={};self.design_sha=None
  if self.root.is_symlink() or self.root.resolve(strict=True)!=self.root:raise ValueError('unsafe run root')
 def _verify_design(self):
  if not callable(self.guard) or not self.guard():raise RuntimeError('physical resource guard required')
  p=self.root/'DESIGN_FROZEN.json'
  if p.is_symlink() or not p.is_file():raise RuntimeError('complete design freeze required before real fitting')
  d=json.loads(p.read_text())
  production=(Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase5b_20261226T110718Z').absolute();marker=self.root/'SYNTHETIC_ONLY'
  if self.root==production:
   if marker.exists() or d.get('scope')!='production':raise ValueError('invalid production scope')
  elif production/'tmp' in self.root.parents:
   if marker.is_symlink() or not marker.is_file() or marker.read_text()!='phase5b-synthetic-fixture-v1\n' or d.get('scope')!='synthetic':raise ValueError('invalid synthetic scope')
  else:raise ValueError('unregistered run root')
  expected_rehearsal='pass' if self.root==production else 'fixture_in_progress'
  if d.get('status')!='frozen_complete' or d.get('pipeline_integrated') is not True or d.get('connected_rehearsal')!=expected_rehearsal or not isinstance(d.get('source_sha256'),dict):raise ValueError('incomplete scientific freeze')
  entries=list((self.root/'phase5b_runner/src').iterdir())
  if any(p.is_symlink() or not p.is_file() or p.suffix not in ('.py','.c') for p in entries):raise ValueError('unexpected frozen source entry')
  inventory={'src/'+p.name for p in entries}|{'launch.sh'}
  if set(d['source_sha256'])!=inventory or 'src/inspect5b.py' not in inventory:raise ValueError('incomplete frozen source inventory')
  for n,h in d['source_sha256'].items():
   path=self.root/'phase5b_runner'/n
   if path.is_symlink() or not path.is_file() or bytes_sha(path)!=h:raise ValueError('frozen implementation changed '+n)
   if self.root!=production:
    actual=production/'phase5b_runner'/n
    if actual.is_symlink() or not actual.is_file() or bytes_sha(actual)!=h:raise ValueError('fixture implementation differs from active production code '+n)
  evidence=('receipts/feature_audit.json','receipts/label_audit.json','receipts/rehearsal.json') if self.root==production else ('receipts/feature_audit.json','receipts/label_audit.json')
  for n in evidence:
   if d.get('evidence_sha256',{}).get(n)!=bytes_sha(self.root/n):raise ValueError('preflight evidence changed '+n)
  self.design_sha=bytes_sha(p)
 def _load(self,fold):
  self._verify_design()
  if fold not in (1,2,3):raise ValueError('invalid fold')
  if fold not in self.cache:
   data,source=training5b.load_training(self.root,fold,self.guard);self.cache={fold:(data,source)}
  return self.cache[fold]
 def _binding(self,fold,kind,key):
  data,source=self._load(fold);return {'design_sha256':self.design_sha,'kind':kind,'key':key,'fold':fold,'sources':source}
 def _folder(self,fold,name):return self.root/'models'/f'fold{fold}'/name
 def head(self,fold,expert):
  if expert not in range(1,7):raise ValueError('expert ID')
  key=f'fold{fold}_E{expert}';binding=self._binding(fold,'expert',key);folder=self._folder(fold,f'E{expert}');prior=store5b.verify(folder,'expert',key,binding)
  if prior is not None:return prior
  data,_=self._load(fold);value=training5b.fit_expert(data['A_fit'],data['A_validation'],expert-1)
  if not self.guard():raise RuntimeError('lost resource guard')
  store5b.commit(folder,'expert',key,binding,value);return store5b.verify(folder,'expert',key,binding)
 def heads(self,fold):return [self.head(fold,i) for i in range(1,7)]
 def bc_forecasts(self,fold):
  heads=self.heads(fold);key=f'fold{fold}_BC';binding=self._binding(fold,'bc_forecasts',key);binding['experts_sha256']=[digest(x) for x in heads];folder=self._folder(fold,'BC');prior=store5b.verify_arrays(folder,'bc_forecasts',key,binding)
  if prior is not None:return prior
  data,_=self._load(fold);value=streams5b.training_forecasts(data,heads)
  if not self.guard():raise RuntimeError('lost resource guard')
  store5b.commit_arrays(folder,'bc_forecasts',key,binding,value);return store5b.verify_arrays(folder,'bc_forecasts',key,binding)
 def allocation(self,fold,width):
  if width not in (4,6):raise ValueError('allocator width')
  heads=self.heads(fold);streams=self.bc_forecasts(fold);name=f'K{width}';key=f'fold{fold}_{name}';binding=self._binding(fold,'allocator',key);binding['experts_sha256']=[digest(x) for x in heads];binding['bc_commit_sha256']=bytes_sha(self._folder(fold,'BC')/'COMMIT.json');folder=self._folder(fold,name);prior=store5b.verify(folder,'allocator',key,binding)
  if prior is not None:return prior
  data,_=self._load(fold);B=data['B_fit'];F=streams5b.select_hits(streams,'B_fit',B['t']);value=models5b.fit_constant(F[:,:width],B['y']);value['weights']=value['weights'].tolist();value['B_fit_hits']=len(B['y'])
  if not self.guard():raise RuntimeError('lost resource guard')
  store5b.commit(folder,'allocator',key,binding,value);return store5b.verify(folder,'allocator',key,binding)
 def single(self,fold):
  heads=self.heads(fold);streams=self.bc_forecasts(fold);key=f'fold{fold}_S';binding=self._binding(fold,'single_selection',key);binding['experts_sha256']=[digest(x) for x in heads];binding['bc_commit_sha256']=bytes_sha(self._folder(fold,'BC')/'COMMIT.json');folder=self._folder(fold,'S');prior=store5b.verify(folder,'single_selection',key,binding)
  if prior is not None:return prior
  data,_=self._load(fold);B=data['B_fit'];F=streams5b.select_hits(streams,'B_fit',B['t']);loss=[training5b._loss(F[:,j],B['y']) for j in range(6)];value={'single_expert':int(np.argmin(np.asarray(loss)))+1,'B_fit_expert_losses':loss,'tie_rule':'lowest expert ID','B_fit_hits':len(B['y'])}
  if not self.guard():raise RuntimeError('lost resource guard')
  store5b.commit(folder,'single_selection',key,binding,value);return store5b.verify(folder,'single_selection',key,binding)
 def calibration(self,fold,policy):
  if policy not in models5b.POLICIES[:12]:raise ValueError('new policy required')
  heads=self.heads(fold);streams=self.bc_forecasts(fold);k4=self.allocation(fold,4);k6=self.allocation(fold,6);select=self.single(fold);key=f'fold{fold}_{policy}';binding=self._binding(fold,'scoring_calibration',key);binding.update(experts_sha256=[digest(x) for x in heads],bc_commit_sha256=bytes_sha(self._folder(fold,'BC')/'COMMIT.json'),allocation_sha256=[digest(k4),digest(k6)],selection_sha256=digest(select));folder=self._folder(fold,'calibration')/policy;prior=store5b.verify(folder,'scoring_calibration',key,binding)
  if prior is not None:return prior
  parent=Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase4a_20261224T143203Z';manifest=json.loads((parent/'CODE_MANIFEST.json').read_text());source=parent/'phase4a_runner/src/phase1_models_ref4a.py'
  if bytes_sha(parent/'CODE_MANIFEST.json')!='ae927d873d9480b73234b341ecb923d7de882c0339a5ec21367b12e2516d08d5' or bytes_sha(source)!=manifest['src/phase1_models_ref4a.py']:raise ValueError('parent calibrator source')
  spec=importlib.util.spec_from_file_location('authenticated_phase4a_calibrator',source);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  data,_=self._load(fold);C=data['C'];F=streams5b.select_hits(streams,'C',C['t']);P=models5b.policies(C['S'],F,np.asarray(k4['weights']),np.asarray(k6['weights']));p=P[:,models5b.POLICIES.index(policy)];result=module.calibrate(p,C['y'],intercept=False,penalty=1e-4)
  if not np.isfinite(result.get('slope',np.nan)) or result['slope']<=0 or result.get('intercept')!=0.:raise ValueError('invalid scoring calibration')
  value={'policy':policy,'slope':float(result['slope']),'intercept':0.,'fallback':result.get('fallback'),'scope':'scoring_only','C_hits':len(C['y'])}
  if not self.guard():raise RuntimeError('lost resource guard')
  store5b.commit(folder,'scoring_calibration',key,binding,value);return store5b.verify(folder,'scoring_calibration',key,binding)
