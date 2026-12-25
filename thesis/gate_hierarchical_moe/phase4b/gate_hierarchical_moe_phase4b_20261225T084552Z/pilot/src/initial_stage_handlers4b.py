"""Authenticated inherited controls and registered real diagonal control."""
import hashlib,json,os,tempfile
from pathlib import Path
import numpy as np
import linked4b,receipt4b
from cross_keys import INHERITED
from context4b import D,M,S,P3

PROTOCOL='cd1f4fa0808d5d5cd03ec47d8f9def6758f9be8e323335086522558494e23e0c'
def sha(p):return receipt4b.sha(Path(p))
def read(p):
 p=Path(p)
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing input '+str(p))
 return json.loads(p.read_bytes())
def once(path,obj):
 path.parent.mkdir(parents=True,mode=0o700,exist_ok=True)
 if path.parent.resolve()!=path.parent:raise ValueError('unsafe output')
 data=(json.dumps(obj,sort_keys=True,allow_nan=False)+'\n').encode()
 if path.exists():
  if path.is_symlink() or path.read_bytes()!=data:raise ValueError('existing verified artifact changed')
  return
 fd,tmp=tempfile.mkstemp(prefix='.initial-',dir=path.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.link(tmp,path);d=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(d)
  finally:os.close(d)
 finally:os.unlink(tmp)

class Initial:
 def __init__(self,root,context):
  self.root=Path(root).resolve(strict=True);self.context=context;self.parent=self.root.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';self.root3=self.root.parent/'gate_hierarchical_moe_phase3a_20261221T222741Z'
 def guard(self):
  if self.context.guard() is not True:raise RuntimeError('lost supervisor guard')
 def _base(self):
  self.guard();r=self.root;p=self.parent
  pins={r/'PROTOCOL.md':PROTOCOL,p/'DESIGN_FROZEN.json':D,p/'CODE_MANIFEST.json':M,p/'SCIENCE_COMPLETE.json':S,self.root3/'CONFIG_FROZEN.json':P3,p/'CONFIG_FROZEN.json':'c54144ed90be3af691d48415a28f912e6c9514abb6af485dfa514b0d1ca25142',p/'pilot/INTEGRATED_VERIFIED.json':'60846cad57921a80c20d2ac78a27115160a0593a463453f6c84fb29f51fd8b97',p/'x0_amendment_seal.json':'32079adbbefa22fbc4d2fbbc763d358f0d7a2593d69cbf9e28efa29da3b8dad7',p/'phase4a_feature_expansion_review_small.zip':'287fe175140c54f8f088d4e9c8008ab8472b723b9c547ff644f1d8aa2ccff3cf',p/'review/tables/intervals.json':'fb78385887d86ceb27cabe184523da4579fb888cb0a11e7c2988ccddfbf3377f',r.parent/'gate_hierarchical_moe/split_manifest.json':'cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f'}
  for path,digest in pins.items():
   if sha(path)!=digest:raise ValueError('predecessor pin '+path.name)
  science=read(p/'SCIENCE_COMPLETE.json');archive=read(p/'ARCHIVE_VERIFIED.json');pre=read(r/'receipts/predecessor_partial.json');line=read(r/'receipts/adoption_lineage.json')
  if science.get('status')!='pass' or science.get('design_sha256')!=D or archive.get('status')!='pass' or archive.get('science_sha256')!=S or archive.get('sha256')!=pins[p/'phase4a_feature_expansion_review_small.zip'] or archive.get('independent',{}).get('status')!='pass':raise ValueError('upstream scientific/archive identity')
  if pre.get('status')!='pass_partial_predecessor_authentication' or pre.get('design_sha256')!=D or len(pre.get('account_refs',[]))!=36:raise ValueError('incomplete initial account verification')
  if line.get('status')!='pass_adoption_lineage' or line.get('parent_design_sha256')!=D or line.get('counts')!={'adopted':18,'adopted_experts':12,'adopted_gates':6}:raise ValueError('amendment adoption verification')
  manifest=read(p/'CODE_MANIFEST.json')
  for n,h in manifest.items():
   if sha(p/'phase4a_runner'/n)!=h:raise ValueError('upstream code changed '+n)
  return science
 def _auth_check(self,step,payload,root):
  self._base();item=read(root/'receipts/initial/authenticated.json')
  expected={'status':'authenticated','protocol_sha256':PROTOCOL,'parent_design_sha256':D,'parent_science_sha256':S,'partial_preflight_sha256':sha(root/'receipts/predecessor_partial.json'),'adoption_lineage_sha256':sha(root/'receipts/adoption_lineage.json')}
  if item!=expected:raise ValueError('authentication record changed')
 def authenticate(self,step,prior):
  self._base();p=self.root/'receipts/initial/authenticated.json';once(p,{'status':'authenticated','protocol_sha256':PROTOCOL,'parent_design_sha256':D,'parent_science_sha256':S,'partial_preflight_sha256':sha(self.root/'receipts/predecessor_partial.json'),'adoption_lineage_sha256':sha(self.root/'receipts/adoption_lineage.json')})
  receipt4b.commit(self.root,step,prior,artifacts=[str(p.relative_to(self.root)),'receipts/predecessor_partial.json','receipts/adoption_lineage.json'],metadata={'parent_design_sha256':D},scientific_check=self._auth_check)
 def _inherited(self,k):
  self.guard();science=read(self.parent/'SCIENCE_COMPLETE.json');forecast=self.parent/'forecasts'/k.upstream/'COMMIT.json';cell=self.parent/'cells'/k.upstream/'COMMIT.json'
  if sha(forecast)!=science['files'][str(forecast.relative_to(self.parent))] or sha(cell)!=science['files'][str(cell.relative_to(self.parent))]:raise ValueError('inherited upstream commit changed')
  c=read(cell);folder=cell.parent/'accounts'/k.policy.replace('|','_');mark=folder/'COMMIT.json';meta=read(mark)
  if c.get('status')!='pass' or c.get('pilot') is not False or c.get('design_sha256')!=D or sha(mark)!=c['accounts'][k.policy] or meta.get('status')!='pass' or meta.get('pilot') is not False or sha(folder/'account.npz')!=meta['sha256']:raise ValueError('inherited account identity')
  spec=meta['spec'];fp=hashlib.sha256(json.dumps(spec,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
  if fp!=meta.get('fingerprint') or spec.get('design_sha256')!=D or spec.get('fold')!=k.fold or spec.get('seed')!=k.e or spec.get('policy')!=k.policy or spec.get('cutoff')!=.2 or spec.get('forecast_sha256')!=read(forecast)['E_sha256']:raise ValueError('inherited account binding')
  a=read(self.root/'receipts'/('model_parity_'+k.name+'.json'));b=read(self.root/'receipts'/('account_state_'+k.name+'.json'))
  if a.get('status')!='pass_diagonal_model_parity' or b.get('status')!='pass_diagonal_account_state' or any(x.get('key')!=k.name or x.get('science_sha256')!=S or x.get('forecast_commit_sha256')!=sha(forecast) for x in (a,b)) or b.get('cell_commit_sha256')!=sha(cell):raise ValueError('inherited independent evidence')
  with np.load(folder/'account.npz',allow_pickle=False) as z:
   dates=linked4b.DATES[linked4b.PARTS[k.fold-1]].copy();daily=z['daily'].copy();ext=z['extrema'].copy()
  economics=cell.parent/'economics.npz'
  if sha(economics)!=c['economics_sha256']:raise ValueError('inherited economics changed')
  with np.load(economics,allow_pickle=False) as z:
   keys=z['keys'].tolist()
   if len(keys)!=22 or len(set(keys))!=22 or k.policy not in keys:raise ValueError('inherited economics key inventory')
   row=keys.index(k.policy)
   if not z['valid'][row].all() or not np.array_equal(daily,z['returns'][row]) or not np.array_equal(ext,z['extrema'][row]):raise ValueError('inherited economics reconciliation')
  return linked4b.Annual(k,dates,daily,ext,'4a')
 def _inherit_check(self,step,payload,root):self._inherited(step.key)
 def inherit(self,step,prior):
  k=step.key;self._inherited(k)
  receipt4b.commit(self.root,step,prior,artifacts=['receipts/model_parity_'+k.name+'.json','receipts/account_state_'+k.name+'.json'],metadata={'parent_science_sha256':S},scientific_check=self._inherit_check)
 def _control(self):return linked4b.diagonal_control([self._inherited(k) for k in INHERITED])
 def _control_check(self,step,payload,root):
  expected=self._control();a=read(root/'receipts/initial/diagonal_control.json')
  if a!={'status':'pass','rows':expected,'scope':'authenticated 4A diagonal fixed-fit reference'}:raise ValueError('diagonal control changed')
 def diagonal_control(self,step,prior):
  rows=self._control();p=self.root/'receipts/initial/diagonal_control.json';once(p,{'status':'pass','rows':rows,'scope':'authenticated 4A diagonal fixed-fit reference'})
  receipt4b.commit(self.root,step,prior,artifacts=[str(p.relative_to(self.root))],metadata={'parent_science_sha256':S},scientific_check=self._control_check)
 def check(self,step,prior):
  validators={'authenticate':self._auth_check,'inherit':self._inherit_check,'diagonal_control':self._control_check}
  if step.op not in validators:raise ValueError('not an initial stage '+step.op)
  return receipt4b.read_verified(self.root,step,prior,scientific_check=validators[step.op])
