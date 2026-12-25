"""Receipt-bound report, science and compact archive stage handlers."""
import json,os,uuid
from pathlib import Path
import numpy as np
import annual_lock4b,archive4b,receipt4b,review4b,science4b
from initial_stage_handlers4b import once,read

class Review:
 def __init__(self,root,context,core,evaluation):
  self.root=Path(root).resolve(strict=True);self.context=context;self.core=core;self.evaluation=evaluation
 def guard(self):
  if self.context.guard() is not True:raise RuntimeError('lost supervisor guard')
 def _report_check(self,step,payload,root):
  self.guard();design=self.core.design();lock=annual_lock4b.verify(root,design);r=read(root/'REPORT_VERIFIED.json');diag=root/'review/diagnostics/AGGREGATE.json';analysis=root/'analysis/COMMIT.json'
  if r.get('status')!='pass' or r.get('synthetic_only') is not False or r.get('design_sha256')!=design or r.get('annual_lock_sha256')!=lock['sha256'] or r.get('diagnostics_sha256')!=receipt4b.sha(diag) or r.get('analysis_commit_sha256')!=receipt4b.sha(analysis) or r.get('counts')!={'annual_accounts':108,'linked_accounts':36,'daily':39456,'contrasts':20,'intervals':60}:raise ValueError('report commitment identity')
  for name,want in r['files'].items():
   p=root/'review'/name
   if p.is_symlink() or p.resolve()!=p or root/'review' not in p.parents or receipt4b.sha(p)!=want:raise ValueError('report artifact changed '+name)
  with np.load(root/'analysis/RESULTS.npz',allow_pickle=False) as a,np.load(root/'review/numeric/canonical.npz',allow_pickle=False) as b:
   if set(a.files)!=set(b.files) or any(not np.array_equal(a[n],b[n]) for n in a.files):raise ValueError('report panel changed')
  for name in ('intervals','matrices'):
   if read(root/'analysis'/(name+'.json'))!=read(root/'review/tables'/(name+'.json')):raise ValueError('report analysis changed '+name)
  ag=read(diag)
  for name in ('matching_totals','gate_stability','reliability','trade_summary','expert_diversity','fit_diagnostics','prediction_summary','feature_support','fixed_benchmark','breakout_masks','expert_prediction'):
   if read(root/'review/tables'/(name+'.json'))!=ag[name]:raise ValueError('report diagnostic mismatch '+name)
 def report(self,step,prior):
  self.guard();marker=self.root/'REPORT_VERIFIED.json'
  if not marker.exists():
   # Preserve any incomplete outputs from a prior interrupted report, but do
   # not move the already verified diagnostics directory.
   review=self.root/'review';items=[review/n for n in ('tables','figures','thesis','numeric','REPORT.md') if (review/n).exists()]
   if items:
    q=self.root/'tmp'/'interrupted'/('report-'+uuid.uuid4().hex);q.mkdir(parents=True,mode=0o700)
    for p in items:
     if p.is_symlink():raise ValueError('unsafe prior report output')
     os.rename(p,q/p.name)
   diag=read(review/'diagnostics/AGGREGATE.json')
   review4b.report(self.root,self.evaluation.records(),diag,guard_check=self.context.guard)
  receipt4b.commit(self.root,step,prior,artifacts=['REPORT_VERIFIED.json'],metadata={'design_sha256':self.core.design()},scientific_check=self._report_check)
 def _science_check(self,step,payload,root):
  if not hasattr(self.context,'stage_check'):raise RuntimeError('complete stage validator is unavailable')
  expected=science4b.validate(root,self.context,payload['dependencies'],self.context.stage_check)
  if read(root/'SCIENCE_COMPLETE.json')!=expected:raise ValueError('science inventory changed')
 def science(self,step,prior):
  self.guard()
  if not hasattr(self.context,'stage_check'):raise RuntimeError('complete stage validator is unavailable')
  science4b.run(self.root,self.context,prior,self.context.stage_check)
  receipt4b.commit(self.root,step,prior,artifacts=['SCIENCE_COMPLETE.json'],metadata={'design_sha256':self.core.design()},scientific_check=self._science_check)
 def _archive_check(self,step,payload,root):
  self.guard();m=read(root/'ARCHIVE_VERIFIED.json');z=root/archive4b.NAME;ind=m.get('independent',{})
  if (m.get('status')!='pass' or m.get('science_sha256')!=receipt4b.sha(root/'SCIENCE_COMPLETE.json') or m.get('report_sha256')!=receipt4b.sha(root/'REPORT_VERIFIED.json') or m.get('path')!=str(z) or m.get('bytes')!=z.stat().st_size or m.get('sha256')!=receipt4b.sha(z) or m.get('members')!=archive4b.verify_zip(z) or m.get('crc') is not True or m.get('exact_manifest') is not True or ind.get('status')!='pass' or ind.get('network_isolated') is not True or ind.get('latex_rebuilt') is not True or any(ind.get(k)!=v for k,v in {'canonical_daily':39456,'annual_accounts':108,'linked_accounts':36,'contrasts':20,'intervals':60}.items())):raise ValueError('archive verification mismatch')
 def archive(self,step,prior):
  self.guard();tmp=self.root/(archive4b.NAME+'.tmp')
  if tmp.exists():
   if tmp.is_symlink():raise ValueError('unsafe interrupted archive')
   q=self.root/'tmp'/'interrupted';q.mkdir(mode=0o700,parents=True,exist_ok=True);os.rename(tmp,q/(tmp.name+'.'+uuid.uuid4().hex))
  if not (self.root/'ARCHIVE_VERIFIED.json').exists():archive4b.run(self.root,guard_check=self.context.guard)
  receipt4b.commit(self.root,step,prior,artifacts=[archive4b.NAME,'ARCHIVE_VERIFIED.json'],metadata={'design_sha256':self.core.design()},scientific_check=self._archive_check)
 def _recheck_payload(self):
  z=self.root/archive4b.NAME;m=read(self.root/'ARCHIVE_VERIFIED.json')
  return {'status':'pass','archive_sha256':receipt4b.sha(z),'archive_receipt_sha256':receipt4b.sha(self.root/'ARCHIVE_VERIFIED.json'),'science_sha256':receipt4b.sha(self.root/'SCIENCE_COMPLETE.json'),'members':archive4b.verify_zip(z),'independent':m['independent']}
 def _verify_archive_check(self,step,payload,root):
  self._archive_check(step,payload,root)
  if read(root/'ARCHIVE_RECHECK.json')!=self._recheck_payload():raise ValueError('archive recheck changed')
 def verify_archive(self,step,prior):
  self.guard();self._archive_check(step,{},self.root);once(self.root/'ARCHIVE_RECHECK.json',self._recheck_payload())
  receipt4b.commit(self.root,step,prior,artifacts=['ARCHIVE_RECHECK.json'],metadata={'design_sha256':self.core.design()},scientific_check=self._verify_archive_check)
 def check(self,step,prior):
  checks={'report':self._report_check,'science':self._science_check,'archive':self._archive_check,'verify_archive':self._verify_archive_check}
  if step.op not in checks:raise ValueError('not a report stage '+step.op)
  return receipt4b.read_verified(self.root,step,prior,scientific_check=checks[step.op])
OPS=frozenset({'report','science','archive','verify_archive'})
def build(root,context,core,evaluation):
 handler=Review(root,context,core,evaluation)
 return {name:getattr(handler,name) for name in OPS},handler.check
