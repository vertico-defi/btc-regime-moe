"""Annual lock, post-lock scoring and paired economic analysis handlers."""
import json,os,tempfile,uuid
from pathlib import Path
import numpy as np
import annual_lock5a,hmmfit5a,linked5a,paired5a,receipt5a,scoring5a
from keys5a import KEYS

def read(p):
 p=Path(p)
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing input '+str(p))
 return json.loads(p.read_text())
def clean(value):
 if isinstance(value,dict):return {str(k):clean(v) for k,v in value.items()}
 if isinstance(value,(list,tuple)):return [clean(v) for v in value]
 if isinstance(value,np.ndarray):return clean(value.tolist())
 if isinstance(value,(np.integer,)):return int(value)
 if isinstance(value,(float,np.floating)):return float(value) if np.isfinite(value) else None
 return value

class Evaluation:
 def __init__(self,root,guard,core,initial,core_stages):self.root=Path(root).resolve(strict=True);self.guard=guard;self.core=core;self.initial=initial;self.core_stages=core_stages
 def _guard(self):
  if self.guard() is not True:raise RuntimeError('guard lost')
 def _account_audit(self,k):
  from stageplan5a import Step
  if k.inherited:self.initial._inherit_check(Step('inherit',k),{},self.root)
  else:self.core_stages._annual_check(Step('annual',k),{},self.root)
  return True
 def _annual_check(self,step,payload,root):
  self._guard();annual_lock5a.verify(root,self.core.design(),self.guard)
 def verify_all_annual(self,step,prior):
  self._guard();annual_lock5a.write(self.root,self.core.design(),self.guard,self._account_audit);receipt5a.commit(self.root,step,prior,artifacts=[annual_lock5a.REL],metadata={'accounts':108},scientific_check=self._annual_check)
 def _score_check(self,step,payload,root):
  self._guard();lock=annual_lock5a.verify(root,self.core.design(),self.guard);k=step.key;records={x['key']:x for x in read(root/annual_lock5a.REL)['records']};r=records[k.name];p=root/'scores'/k.name/'score.json';v=read(p);b=v.get('bindings',{})
  if v.get('status')!='pass_post_account_scoring' or v.get('key')!=k.name or v.get('design_sha256')!=self.core.design() or v.get('annual_lock_verified') is not True or v.get('annual_lock_sha256')!=lock['sha256'] or b.get('forecast_commit_sha256')!=r['forecast_commit_sha256'] or b.get('account_commit_sha256')!=r['account_commit_sha256'] or len(v.get('prediction',[]))!=6 or len(v.get('expert_prediction',[]))!=12 or len(v.get('expert_diversity',[]))!=6 or len(v.get('gate_stability',[]))!=3:raise ValueError('post-lock score mismatch '+k.name)
 def score(self,step,prior):
  result=scoring5a.run(self.core,step.key);receipt5a.commit(self.root,step,prior,artifacts=[result['path']],metadata={'key':step.key.name},scientific_check=self._score_check)
 def _diagnostic_check(self,step,payload,root):
  self._guard();lock=annual_lock5a.verify(root,self.core.design(),self.guard);v=read(root/'review/diagnostics/AGGREGATE.json')
  if v.get('status')!='pass_post_lock_diagnostics' or v.get('design_sha256')!=self.core.design() or v.get('annual_lock_sha256')!=lock['sha256'] or v.get('counts')!={'state_folds':3,'unique_banks':9,'expert_pairs':54,'routing_comparisons':54,'trade_comparisons':108,'accounts':108}:raise ValueError('diagnostic inventory mismatch')
  if len(v.get('states',[]))!=3 or len(v.get('expert_banks',[]))!=9 or len(v.get('routing_room',[]))!=54 or len(v.get('trade_matching',[]))!=108 or len(v.get('trade_summary',[]))!=108:raise ValueError('missing diagnostic records')
  ctl=v['predecessor_diversity_control']
  if round(ctl['forecast_correlation_mean'],4)!=.9754 or round(ctl['direction_disagreement_mean'],4)!=.0620:raise ValueError('predecessor diversity control')
  for row in v['trade_matching']:
   if row['left_entries']!=row['common_same']+row['opposite']+row['left_only'] or row['right_entries']!=row['common_same']+row['opposite']+row['right_only']:raise ValueError('trade matching conservation')
 def diagnostics(self,step,prior):
  import diagnostics5a
  r=diagnostics5a.Diagnostics(self.core).run();receipt5a.commit(self.root,step,prior,artifacts=[r['path']],metadata={'design_sha256':self.core.design()},scientific_check=self._diagnostic_check)
 def records(self):
  self._guard();annual_lock5a.verify(self.root,self.core.design(),self.guard);base=self.root.parent;p4a=base/'gate_hierarchical_moe_phase4a_20261224T143203Z';p4b=base/'gate_hierarchical_moe_phase4b_20261225T084552Z';out=[]
  for k in KEYS:
   if k.inherited and k.source=='4a':p=p4a/'cells'/f'fold{k.fold}_seed{k.e}'/'accounts'/f'X1_{k.arm}_p20'/'account.npz'
   elif k.inherited:p=p4b/'accounts'/k.name/'account.npz'
   else:p=self.root/'accounts'/k.name/'account.npz'
   with np.load(p,allow_pickle=False) as z:d=z['daily'].copy();ext=z['extrema'].copy()
   out.append(linked5a.Annual(k,linked5a.DATES[linked5a.PARTS[k.fold-1]].copy(),d,ext,k.source if k.inherited else '5a'))
  return out
 def _analysis_values(self):
  daily,ext=linked5a.assemble(self.records());metrics=linked5a.economics(daily,ext);sh=metrics['sharpe'];A,N,AH,NH=(sh[...,i,j] for i,j in ((0,0),(0,1),(1,0),(1,1)));matrices={'DH':NH-AH,'D0':N-A,'GN':NH-N,'GA':AH-A,'I':(NH-AH)-(N-A)};intervals=paired5a.infer(daily)
  return daily,ext,metrics,matrices,intervals
 def _analysis_check(self,step,payload,root):
  self._guard();lock=annual_lock5a.verify(root,self.core.design(),self.guard);p=root/'analysis';m=read(p/'COMMIT.json')
  expected={'status':'pass','design_sha256':self.core.design(),'annual_lock_sha256':lock['sha256'],'results_sha256':receipt5a.sha(p/'RESULTS.npz'),'intervals_sha256':receipt5a.sha(p/'intervals.json'),'matrices_sha256':receipt5a.sha(p/'matrices.json'),'counts':{'annual':108,'linked':36,'daily':39456,'contrasts':10,'intervals':30}}
  if m!=expected:raise ValueError('analysis commitment mismatch')
  with np.load(p/'RESULTS.npz',allow_pickle=False) as z:daily=z['daily'];ext=z['extrema'];dates=z['dates']
  if not np.array_equal(dates,linked5a.DATES):raise ValueError('analysis date clock')
  sh=linked5a.economics(daily,ext)['sharpe'];A,N,AH,NH=(sh[...,i,j] for i,j in ((0,0),(0,1),(1,0),(1,1)));matrices={'DH':NH-AH,'D0':N-A,'GN':NH-N,'GA':AH-A,'I':(NH-AH)-(N-A)}
  if read(p/'matrices.json')!=clean(matrices):raise ValueError('analysis matrix mismatch')
  rows=read(p/'intervals.json');lookup={(r['contrast'],r['block_days']):r for r in rows}
  if len(rows)!=30 or set(lookup)!={(n,L) for n in paired5a.NAMES for L in (7,3,14)}:raise ValueError('registered contrast inventory')
  points=paired5a.contrasts(sh)
  for i,name in enumerate(paired5a.NAMES):
   for L in (7,3,14):
    r=lookup[name,L];estimate=float(points[i]) if np.isfinite(points[i]) else None
    if r['estimate']!=estimate or not isinstance(r['valid'],int) or not 0<=r['valid']<=5000 or r['undefined']!=5000-r['valid'] or r['conditional_on_finite']!=(r['valid']!=5000):raise ValueError('contrast point or count mismatch')
    if r['valid'] and (r['lower'] is None or r['upper'] is None or r['lower']>r['upper']):raise ValueError('invalid confidence interval')
    if not r['valid'] and (r['lower'] is not None or r['upper'] is not None):raise ValueError('undefined interval must be explicit')
  expected_control={7:(-.09976192177498784,-.26998131422408644,.06060255098440218),3:(-.09976192177498784,-.26095558866443935,.061958200131458835),14:(-.09976192177498784,-.27890115383495473,.04977474018745381)}
  for L,ref in expected_control.items():
   r=lookup['D0_off',L]
   if r['valid']!=5000 or not np.allclose([r['estimate'],r['lower'],r['upper']],ref,rtol=0,atol=1e-10):raise ValueError('mandatory predecessor control mismatch')
 def analysis(self,step,prior):
  self._guard();design=self.core.design();lock=annual_lock5a.verify(self.root,design,self.guard);p=self.root/'analysis';p.mkdir(mode=0o700,parents=True,exist_ok=True);commit=p/'COMMIT.json'
  if not commit.exists():
   daily,ext,metrics,matrices,intervals=self._analysis_values();dest=p/'RESULTS.npz'
   for v in (dest,p/'intervals.json',p/'matrices.json'):
    if v.is_symlink():raise ValueError('unsafe unfinished analysis')
    if v.exists():os.rename(v,v.with_name(v.name+'.interrupted.'+uuid.uuid4().hex))
   fd,tmp=tempfile.mkstemp(dir=p,prefix='.analysis-',suffix='.npz')
   try:
    with os.fdopen(fd,'wb') as f:np.savez_compressed(f,daily=daily,extrema=ext,dates=linked5a.DATES);f.flush();os.fsync(f.fileno())
    os.link(tmp,dest)
   finally:Path(tmp).unlink(missing_ok=True)
   for path,obj in ((p/'intervals.json',intervals),(p/'matrices.json',matrices)):hmmfit5a._write_once(path,(json.dumps(clean(obj),sort_keys=True,allow_nan=False)+'\n').encode())
   m={'status':'pass','design_sha256':design,'annual_lock_sha256':lock['sha256'],'results_sha256':receipt5a.sha(dest),'intervals_sha256':receipt5a.sha(p/'intervals.json'),'matrices_sha256':receipt5a.sha(p/'matrices.json'),'counts':{'annual':108,'linked':36,'daily':39456,'contrasts':10,'intervals':30}}
   hmmfit5a._write_once(commit,(json.dumps(m,sort_keys=True)+'\n').encode())
  receipt5a.commit(self.root,step,prior,artifacts=[f'analysis/{n}' for n in ('RESULTS.npz','intervals.json','matrices.json','COMMIT.json')],metadata={'design_sha256':design},scientific_check=self._analysis_check)
 def check(self,step,prior):
  validators={'verify_all_annual':self._annual_check,'score':self._score_check,'diagnostics':self._diagnostic_check,'analysis':self._analysis_check}
  if step.op not in validators:raise ValueError('not an evaluation stage')
  return receipt5a.read_verified(self.root,step,prior,scientific_check=validators[step.op])
