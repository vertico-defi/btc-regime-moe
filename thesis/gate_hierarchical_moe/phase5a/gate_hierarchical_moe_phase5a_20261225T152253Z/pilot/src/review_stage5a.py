"""Receipt-bound report, scientific acceptance and independent archive stages."""
import json,os,uuid
from pathlib import Path
import annual_lock5a,archive5a,hmmfit5a,receipt5a,report5a,science5a

def read(p):
 p=Path(p)
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing review artifact '+str(p))
 return json.loads(p.read_text())
class Review:
 def __init__(self,root,ctx,core):self.root=Path(root).resolve(strict=True);self.ctx=ctx;self.core=core
 def _guard(self):
  if self.ctx.guard() is not True:raise RuntimeError('guard lost')
 def _report_check(self,step,payload,root):
  self._guard();d=self.core.design();lock=annual_lock5a.verify(root,d,self.ctx.guard);r=read(root/'REPORT_VERIFIED.json')
  if r.get('status')!='pass' or r.get('synthetic_only') is not False or r.get('design_sha256')!=d or r.get('annual_lock_sha256')!=lock['sha256'] or r.get('analysis_sha256')!=receipt5a.sha(root/'analysis/COMMIT.json') or r.get('diagnostics_sha256')!=receipt5a.sha(root/'review/diagnostics/AGGREGATE.json') or r.get('counts')!={'annual':108,'linked':36,'daily':39456,'contrasts':10,'intervals':30} or r.get('pdf_no_shell_escape') is not True or r.get('pdf_layout',{}).get('status')!='pass':raise ValueError('report commitment mismatch')
  for rel,want in r['files'].items():
   p=root/'review'/rel
   if p.is_symlink() or p.resolve()!=p or root/'review' not in p.parents or receipt5a.sha(p)!=want:raise ValueError('report artifact changed '+rel)
 def report(self,step,prior):
  self._guard();marker=self.root/'REPORT_VERIFIED.json'
  if not marker.exists():
   review=self.root/'review';items=[review/n for n in ('tables','figures','thesis','numeric','REPORT.md','FEATURE_DICTIONARY.md','REPRODUCE.md','PROVENANCE.json') if (review/n).exists()]
   if items:
    q=self.root/'tmp'/'interrupted'/('report-'+uuid.uuid4().hex);q.mkdir(parents=True,mode=0o700)
    for p in items:
     if p.is_symlink():raise ValueError('unsafe prior report output')
     os.rename(p,q/p.name)
   report5a.run(self.root,self.core.design(),self.ctx.guard)
  receipt5a.commit(self.root,step,prior,artifacts=['REPORT_VERIFIED.json'],metadata={'design_sha256':self.core.design()},scientific_check=self._report_check)
 def _science_check(self,step,payload,root):
  if not hasattr(self.ctx,'stage_check'):raise RuntimeError('stage validator missing')
  if read(root/'SCIENCE_COMPLETE.json')!=science5a.validate(root,self.ctx,payload['dependencies'],self.ctx.stage_check):raise ValueError('scientific inventory changed')
 def science(self,step,prior):
  self._guard();science5a.run(self.root,self.ctx,prior,self.ctx.stage_check);receipt5a.commit(self.root,step,prior,artifacts=['SCIENCE_COMPLETE.json'],metadata={'design_sha256':self.core.design()},scientific_check=self._science_check)
 def _archive_check(self,step,payload,root):
  self._guard();m=read(root/'ARCHIVE_VERIFIED.json');z=root/archive5a.NAME;ind=m.get('independent',{})
  if m.get('status')!='pass' or m.get('science_sha256')!=receipt5a.sha(root/'SCIENCE_COMPLETE.json') or m.get('report_sha256')!=receipt5a.sha(root/'REPORT_VERIFIED.json') or m.get('path')!=str(z) or m.get('bytes')!=z.stat().st_size or m.get('sha256')!=receipt5a.sha(z) or m.get('members')!=archive5a.verify_zip(z) or m.get('crc') is not True or m.get('exact_manifest') is not True or ind.get('status')!='pass' or ind.get('network_isolated') is not True or ind.get('latex_rebuilt') is not True or any(ind.get(k)!=v for k,v in {'canonical_daily':39456,'annual_accounts':108,'linked_accounts':36,'contrasts':10,'intervals':30,'routing_rows':54,'matching_rows':108}.items()):raise ValueError('archive verification mismatch')
 def archive(self,step,prior):
  self._guard();tmp=self.root/(archive5a.NAME+'.tmp')
  if tmp.exists():
   if tmp.is_symlink():raise ValueError('unsafe interrupted archive')
   q=self.root/'tmp'/'interrupted';q.mkdir(mode=0o700,parents=True,exist_ok=True);os.rename(tmp,q/(tmp.name+'.'+uuid.uuid4().hex))
  if not (self.root/'ARCHIVE_VERIFIED.json').exists():archive5a.run(self.root,guard_check=self.ctx.guard)
  receipt5a.commit(self.root,step,prior,artifacts=[archive5a.NAME,'ARCHIVE_VERIFIED.json'],metadata={'design_sha256':self.core.design()},scientific_check=self._archive_check)
 def _recheck(self):
  z=self.root/archive5a.NAME;m=read(self.root/'ARCHIVE_VERIFIED.json');return {'status':'pass','archive_sha256':receipt5a.sha(z),'archive_receipt_sha256':receipt5a.sha(self.root/'ARCHIVE_VERIFIED.json'),'science_sha256':receipt5a.sha(self.root/'SCIENCE_COMPLETE.json'),'members':archive5a.verify_zip(z),'independent':m['independent']}
 def _verify_archive_check(self,step,payload,root):
  self._archive_check(step,payload,root)
  if read(root/'ARCHIVE_RECHECK.json')!=self._recheck():raise ValueError('archive recheck changed')
 def verify_archive(self,step,prior):
  self._archive_check(step,{},self.root);hmmfit5a._write_once(self.root/'ARCHIVE_RECHECK.json',(json.dumps(self._recheck(),sort_keys=True)+'\n').encode());receipt5a.commit(self.root,step,prior,artifacts=['ARCHIVE_RECHECK.json'],metadata={'design_sha256':self.core.design()},scientific_check=self._verify_archive_check)
 def check(self,step,prior):
  validators={'report':self._report_check,'science':self._science_check,'archive':self._archive_check,'verify_archive':self._verify_archive_check}
  if step.op not in validators:raise ValueError('not a review stage')
  return receipt5a.read_verified(self.root,step,prior,scientific_check=validators[step.op])
