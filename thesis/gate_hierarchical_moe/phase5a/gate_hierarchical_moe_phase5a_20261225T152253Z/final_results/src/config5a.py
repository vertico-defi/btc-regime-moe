"""Freeze the production inventory only after a fully verified pilot."""
import json
from pathlib import Path
import hmmfit5a,receipt5a

def read(p):
 p=Path(p)
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing config input')
 return json.loads(p.read_text())
class Config:
 def __init__(self,root,guard,core,recovery):self.root=Path(root).resolve(strict=True);self.guard=guard;self.core=core;self.recovery=recovery
 def payload(self):
  if self.guard() is not True:raise RuntimeError('guard lost')
  design=self.core.design();p=read(self.root/'pilot/INTEGRATED_VERIFIED.json');self.recovery.validate(None,None,self.root)
  if p.get('status')!='pass' or p.get('design_sha256')!=design or p.get('canonical_accounts')!=4 or set(p.get('recovery',{}))!={'em','filter','gate','replay'}:raise ValueError('complete real pilot required')
  return {'status':'frozen_complete','design_sha256':design,'pilot_sha256':hmmfit5a.sha(self.root/'pilot/INTEGRATED_VERIFIED.json'),'upstream_packages':9,'crossed_cells':27,'hmm_selected':3,'hmm_attempts':9,'new_gates':54,'inherited_gates':54,'new_scoring_slopes':54,'inherited_scoring_slopes':54,'new_annual_accounts':54,'inherited_annual_accounts':54,'annual_accounts':108,'linked_accounts':36,'daily_returns':39456,'contrasts':10,'intervals':30,'screen':'p20','costs':0,'reserved_start_ms':1767225600000}
 def validate(self,step,payload,root):
  if read(root/'CONFIG_FROZEN.json')!=self.payload():raise ValueError('production configuration changed')
 def run(self,step,prior):
  hmmfit5a._write_once(self.root/'CONFIG_FROZEN.json',(json.dumps(self.payload(),sort_keys=True,allow_nan=False)+'\n').encode());receipt5a.commit(self.root,step,prior,artifacts=['CONFIG_FROZEN.json','pilot/INTEGRATED_VERIFIED.json'],metadata={'design_sha256':self.core.design()},scientific_check=self.validate)
