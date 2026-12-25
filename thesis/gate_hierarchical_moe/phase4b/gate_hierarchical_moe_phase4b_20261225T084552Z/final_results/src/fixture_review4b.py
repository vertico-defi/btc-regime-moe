"""Synthetic-only review adapter around the real report/archive functions.

This cannot run in production. It validates fixture artifacts and known
analytical expectations; its receipts are synthetic scoped by receipt4b.
"""
from pathlib import Path
import numpy as np
import fixture_annual_lock4b as lock,receipt4b,review4b,stageplan
from initial_stage_handlers4b import once,read
from review_stage_handlers4b import Review

class FixtureReview(Review):
 def __init__(self,root,context,core,evaluation):
  super().__init__(root,context,core,evaluation)
  prod=(Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase4b_20261225T084552Z').resolve(strict=True)
  if prod/'tmp' not in self.root.parents or receipt4b._scope(self.root)!='synthetic':raise ValueError('isolated fixture required')
 def _report_check(self,step,payload,root):
  self.guard();design=self.core.design();lock.verify(root,design);r=read(root/'REPORT_VERIFIED.json')
  if r.get('status')!='pass' or r.get('synthetic_only') is not True or r.get('design_sha256')!=design or r.get('counts')!={'annual_accounts':108,'linked_accounts':36,'daily':39456,'contrasts':20,'intervals':60}:raise ValueError('synthetic report commitment')
  for name,want in r['files'].items():
   p=root/'review'/name
   if p.is_symlink() or p.resolve()!=p or root/'review' not in p.parents or receipt4b.sha(p)!=want:raise ValueError('synthetic report file changed')
  with np.load(root/'analysis/RESULTS.npz',allow_pickle=False) as a,np.load(root/'review/numeric/canonical.npz',allow_pickle=False) as b:
   if set(a.files)!=set(b.files) or any(not np.array_equal(a[n],b[n]) for n in a.files):raise ValueError('synthetic report panel')
  for name in ('intervals','matrices'):
   if read(root/'analysis'/(name+'.json'))!=read(root/'review/tables'/(name+'.json')):raise ValueError('synthetic report statistics')
  rows=read(root/'review/tables/intervals.json')
  if len(rows)!=60 or any(r['estimate'] is not None or r['valid']!=0 or r['undefined']!=5000 for r in rows):raise ValueError('synthetic known-answer intervals')
 def report(self,step,prior):
  self.guard();diag=read(self.root/'review/diagnostics/AGGREGATE.json')
  if not (self.root/'REPORT_VERIFIED.json').exists():review4b.report(self.root,self.evaluation.records(),diag,guard_check=self.context.guard,synthetic_only=True)
  receipt4b.commit(self.root,step,prior,artifacts=['REPORT_VERIFIED.json'],metadata={'scope':'synthetic-only','design_sha256':self.core.design()},scientific_check=self._report_check)
 def _science_payload(self,prior):
  self.guard();design=self.core.design();evidence=lock.verify(self.root,design)
  expected=[]
  for s in stageplan.PLAN:
   if s.op=='science':break
   if s.op!='rehearsal':expected.append(s)
  if set(prior)!={s.name for s in expected}:raise ValueError('incomplete synthetic prior registry')
  previous={}
  for s in expected:
   v=self.context.stage_check(s,previous)
   if v!=prior[s.name]:raise ValueError('synthetic prior mismatch '+s.name)
   previous[s.name]=v
  report=read(self.root/'REPORT_VERIFIED.json');diag=read(self.root/'review/diagnostics/AGGREGATE.json')
  if report.get('status')!='pass' or report.get('synthetic_only') is not True or report.get('design_sha256')!=design or diag.get('scope')!='synthetic-only' or diag.get('annual_lock_sha256')!=evidence['sha256']:raise ValueError('synthetic report/science mismatch')
  return {'status':'pass','scope':'synthetic-only','design_sha256':design,'annual_lock_sha256':evidence['sha256'],'report_sha256':receipt4b.sha(self.root/'REPORT_VERIFIED.json'),'prior_count':len(previous),'counts':{'annual':108,'linked':36,'daily':39456,'contrasts':20,'intervals':60}}
 def _science_check(self,step,payload,root):
  if read(root/'SCIENCE_COMPLETE.json')!=self._science_payload(payload['dependencies']):raise ValueError('synthetic science changed')
 def science(self,step,prior):
  self.guard();once(self.root/'SCIENCE_COMPLETE.json',self._science_payload(prior))
  receipt4b.commit(self.root,step,prior,artifacts=['SCIENCE_COMPLETE.json'],metadata={'scope':'synthetic-only','design_sha256':self.core.design()},scientific_check=self._science_check)

def build(root,context,core,evaluation):
 handler=FixtureReview(root,context,core,evaluation)
 ops={'report','science','archive','verify_archive'}
 return {name:getattr(handler,name) for name in ops},handler.check
