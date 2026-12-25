"""Fail-closed scientific design seal, only after connected rehearsal."""
import json,platform,subprocess
from pathlib import Path
import hmmfit5a,receipt5a,stageplan5a
from keys5a import KEYS

PROTOCOL='d371c6efd9e35d5f0f83e8b388fd958e020ab66fd6c5dd0bdf1bbd7b25feadf6'
def read(p):
 p=Path(p)
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing freeze input '+str(p))
 return json.loads(p.read_text())
def source_inventory(root):
 kit=root/'phase5a_runner';files={}
 for p in sorted((kit/'src').iterdir()):
  if p.is_dir() or p.is_symlink() or p.suffix not in ('.py','.c'):raise ValueError('unexpected runner source entry '+p.name)
  files['src/'+p.name]=hmmfit5a.sha(p)
 files['launch.sh']=hmmfit5a.sha(kit/'launch.sh');return files

class Freeze:
 def __init__(self,root,ctx,library):self.root=Path(root).resolve(strict=True);self.ctx=ctx;self.library=Path(library).resolve(strict=True)
 def _guard(self):
  if self.ctx.guard() is not True:raise RuntimeError('freeze requires resource guard')
 def _design(self,prior):
  self._guard();import numpy,scipy,torch,pyarrow,pandas,matplotlib,rehearsal5a,handlers5a
  handlers5a.require_complete();proof=rehearsal5a.verify(self.root)
  if prior.get('rehearsal')!=receipt5a.sha(self.root/'receipts/stages/rehearsal.json'):raise ValueError('rehearsal not bound to stage chain')
  err=read(self.root/'receipts/protocol_erratum.json')
  if err.get('status')!='authorized_protocol_table_erratum' or err.get('protocol_upper_lower')!=[249,255] or err.get('authenticated_upper_lower')!=[255,249] or err.get('scientific_design_changed') is not False:raise ValueError('fold-3 count discrepancy remains unresolved')
  evidence={}
  for rel in ('receipts/preliminary_authentication.json','receipts/control_sources.json','receipts/hmm_clock_join.json','receipts/emission_audits.json','receipts/training_label_audit.json','receipts/protocol_erratum.json','space_budget.json','phase5a_runner/bin/KERNEL_BUILD.json',proof['path']):evidence[rel]=receipt5a.sha(self.root/rel)
  for f in (1,2,3):
   for e in (42,43,44):
    rel=f'receipts/upstream_banks/fold{f}_seed{e}.json';evidence[rel]=receipt5a.sha(self.root/rel)
  for k in KEYS:
   if k.inherited:
    for sub in ('inherited_forecasts','inherited_accounts'):
     rel=f'receipts/{sub}/{k.name}.json';evidence[rel]=receipt5a.sha(self.root/rel)
  if evidence[proof['path']]!=proof['sha256']:raise ValueError('rehearsal evidence binding')
  sources=source_inventory(self.root)
  kernel=read(self.root/'phase5a_runner/bin/KERNEL_BUILD.json')
  if kernel.get('source_sha256')!=sources['src/hmm_kernel5a.c'] or kernel.get('binary_sha256')!=hmmfit5a.sha(self.library) or kernel.get('flags')!=['-std=c11','-O2','-fPIC','-shared','-fno-fast-math','-ffp-contract=off']:raise ValueError('kernel build receipt mismatch')
  if hmmfit5a.sha(self.root/'PROTOCOL.md')!=PROTOCOL:raise ValueError('protocol changed')
  if self.library.is_symlink() or self.root not in self.library.parents:raise ValueError('kernel outside private run')
  counts={'upstream_packages':9,'crossed_cells':27,'hmm_selected':3,'hmm_attempts':9,'inherited_gates':54,'new_gates':54,'annual':108,'linked':36,'daily':39456,'contrasts':10,'intervals':30}
  design={'status':'frozen_complete','pipeline_integrated':True,'protocol_sha256':PROTOCOL,'source_sha256':sources,'evidence_sha256':evidence,'kernel_sha256':hmmfit5a.sha(self.library),'kernel_build_flags':['-std=c11','-O2','-fPIC','-shared','-fno-fast-math','-ffp-contract=off'],'registered_keys':[k.name for k in KEYS],'registered_schedule':[s.name for s in stageplan5a.PLAN],'counts':counts,'hmm':{'states':6,'emissions':['log_v','signed_displacement_10m'],'start_persistence':[.93,.93,.75],'pseudocount':.001,'variance_floor':.0025,'tolerance':1e-6,'consecutive':3,'updates':100,'monotonic_tolerance':1e-9,'tie_tolerance':1e-10},'gate':{'X1_width':13,'X1H_width':19,'experts':4,'adam_lr':.001,'batch':512,'max_epochs':300,'patience':20,'min_improvement':1e-7},'evaluation':{'screen':'p20','costs':0,'primary':'DH_all','blocks':[7,3,14],'draws':5000,'reserved_start_ms':1767225600000},'guard':{'worker_count':1,'max_threads':1,'minimum_nice':15,'idle_io':True,'poll_seconds':2,'heartbeat_max_age_seconds':3,'minimum_available_gib':2,'healthy_samples':3},'exclusions':['2026 market observations','live observations','new expert training','real trading','model parameters and individual records from publication'],'versions':{'python':platform.python_version(),'numpy':numpy.__version__,'scipy':scipy.__version__,'torch':str(torch.__version__),'pyarrow':pyarrow.__version__,'pandas':pandas.__version__,'matplotlib':matplotlib.__version__,'git':subprocess.check_output(['git','--version'],text=True,timeout=10).splitlines()[0],'pdflatex':subprocess.check_output(['pdflatex','--version'],text=True,timeout=10).splitlines()[0]}}
  return design,sources
 def validate(self,step,payload,root):
  d=read(root/'DESIGN_FROZEN.json');m=read(root/'CODE_MANIFEST.json')
  if d.get('status')!='frozen_complete' or d.get('pipeline_integrated') is not True or d.get('protocol_sha256')!=PROTOCOL or m!=d.get('source_sha256') or m!=source_inventory(root) or d.get('kernel_sha256')!=hmmfit5a.sha(self.library) or d.get('registered_schedule')!=[s.name for s in stageplan5a.PLAN] or len(d.get('registered_keys',[]))!=108:raise ValueError('design identity or sources changed')
  for rel,want in d['evidence_sha256'].items():
   if receipt5a.sha(root/rel)!=want:raise ValueError('frozen evidence changed '+rel)
  import rehearsal5a
  proof=rehearsal5a.verify(root)
  if d['evidence_sha256'].get(proof['path'])!=proof['sha256']:raise ValueError('connected rehearsal changed')
 def run(self,step,prior):
  design,manifest=self._design(prior);hmmfit5a._write_once(self.root/'CODE_MANIFEST.json',(json.dumps(manifest,sort_keys=True)+'\n').encode());hmmfit5a._write_once(self.root/'DESIGN_FROZEN.json',(json.dumps(design,sort_keys=True,allow_nan=False)+'\n').encode());receipt5a.commit(self.root,step,prior,artifacts=['CODE_MANIFEST.json','DESIGN_FROZEN.json','space_budget.json'],metadata={'protocol_sha256':PROTOCOL},scientific_check=self.validate)
