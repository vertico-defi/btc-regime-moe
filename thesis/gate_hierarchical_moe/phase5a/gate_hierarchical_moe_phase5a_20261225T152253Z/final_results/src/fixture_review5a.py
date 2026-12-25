"""Synthetic-only report and science handlers using real report/archive code."""
import json
import fixture_lock5a as lock,receipt5a,report5a,science5a
from review_stage5a import Review,read

class FixtureReview(Review):
 def __init__(self,root,ctx,core):
  super().__init__(root,ctx,core)
  if receipt5a._scope(self.root)!='synthetic':raise ValueError('synthetic review forbidden in production')
 def _report_check(self,step,payload,root):
  evidence=lock.verify(root,self.core.design());r=read(root/'REPORT_VERIFIED.json')
  if r.get('status')!='pass' or r.get('synthetic_only') is not True or r.get('annual_lock_sha256')!=evidence['sha256'] or r.get('pdf_layout',{}).get('status')!='pass':raise ValueError('synthetic report commitment')
  for rel,want in r['files'].items():
   if receipt5a.sha(root/'review'/rel)!=want:raise ValueError('synthetic report artifact changed '+rel)
 def report(self,step,prior):
  self._guard();report5a.run(self.root,self.core.design(),self.ctx.guard,fixture_lock=lock.verify);receipt5a.commit(self.root,step,prior,artifacts=['REPORT_VERIFIED.json'],metadata={'scope':'synthetic-only'},scientific_check=self._report_check)
 def _science_check(self,step,payload,root):
  if read(root/'SCIENCE_COMPLETE.json')!=science5a.validate(root,self.ctx,payload['dependencies'],self.ctx.stage_check,fixture_lock=lock.verify):raise ValueError('synthetic scientific inventory changed')
 def science(self,step,prior):
  science5a.run(self.root,self.ctx,prior,self.ctx.stage_check,fixture_lock=lock.verify);receipt5a.commit(self.root,step,prior,artifacts=['SCIENCE_COMPLETE.json'],metadata={'scope':'synthetic-only'},scientific_check=self._science_check)
