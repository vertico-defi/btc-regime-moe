"""Receipt-bound publication queue; network attempts never block science.

Queue stages persist immutable local requests. A single background thread in the
owned worker attempts publication serially under the same guard. At the final
publication stage, retries and fetched-blob verification may leave publication
pending, but completed science and the review archive remain intact.
"""
import json,queue,threading
from pathlib import Path
import publish4b,receipt4b,verify4b
from initial_stage_handlers4b import once,read

class Publication:
 def __init__(self,root,context,core):
  self.root=Path(root).resolve(strict=True);self.context=context;self.core=core;self.jobs=None;self.thread=None
 def guard(self):
  if self.context.guard() is not True:raise RuntimeError('lost supervisor guard')
 def _request(self,stage):
  self.guard();design=self.core.design();result={'schema':'phase4b-publication-request-v1','stage':stage,'design_sha256':design}
  if stage in ('pilot','final_results'):result['pilot_sha256']=receipt4b.sha(self.root/'pilot/INTEGRATED_VERIFIED.json')
  if stage=='final_results':result.update(science_sha256=receipt4b.sha(self.root/'SCIENCE_COMPLETE.json'),archive_receipt_sha256=receipt4b.sha(self.root/'ARCHIVE_VERIFIED.json'))
  return result
 def _queued_check(self,step,payload,root):
  stage=step.op.removeprefix('queue_');p=root/'publication/queue'/(stage+'.json')
  if read(p)!=self._request(stage):raise ValueError('publication request changed '+stage)
 def _background(self):
  while True:
   stage=self.jobs.get()
   try:
    if stage is None:return
    try:publish4b.attempt(self.root,stage,guard_check=self.context.guard)
    except Exception as exc:
     # Publication is independent of scientific progress. Preserve the queued
     # request and let the final publication-only retry surface the failure.
     print('publication background error',stage,type(exc).__name__,str(exc)[:300],flush=True)
   finally:self.jobs.task_done()
 def _submit(self,stage):
  if self.thread is None:
   self.jobs=queue.Queue();self.thread=threading.Thread(target=self._background,name='phase4b-publication',daemon=True);self.thread.start()
  self.jobs.put(stage)
 def enqueue(self,step,prior):
  self.guard();stage=step.op.removeprefix('queue_')
  if stage not in publish4b.STAGES:raise ValueError('invalid publication stage')
  target=self.root/'publication/queue'/(stage+'.json');target.parent.mkdir(mode=0o700,parents=True,exist_ok=True);once(target,self._request(stage))
  receipt4b.commit(self.root,step,prior,artifacts=[str(target.relative_to(self.root))],metadata={'design_sha256':self.core.design(),'stage':stage},scientific_check=self._queued_check)
  self._submit(stage)
 def _publication_check(self,step,payload,root):
  q=read(root/'GITHUB_VERIFIED.json')
  if q.get('status')!='pass' or q.get('branch')!='main' or set(q.get('milestones',{}))!=set(publish4b.STAGES):raise ValueError('GitHub milestone verification missing')
  for stage in publish4b.STAGES:
   item=q['milestones'][stage]
   if item.get('status')!='verified' or item.get('stage')!=stage or not isinstance(item.get('commit'),str) or len(item['commit'])!=40:raise ValueError('bad GitHub milestone '+stage)
 def verify_publication(self,step,prior):
  self.guard()
  if self.jobs is not None:self.jobs.join()
  for stage in publish4b.STAGES:
   if publish4b.attempt(self.root,stage,guard_check=self.context.guard) is None:
    from scheduler4b import _status
    _status(self.root,{'phase':'SCIENCE_COMPLETE_PUBLICATION_PENDING','stage':stage,'reason':'publication attempt pending; scientific artifacts preserved'})
    raise RuntimeError('GitHub publication pending: '+stage)
  publish4b.verify_all(self.root,guard_check=self.context.guard)
  receipt4b.commit(self.root,step,prior,artifacts=['GITHUB_VERIFIED.json'],metadata={'design_sha256':self.core.design()},scientific_check=self._publication_check)
 def _final_check(self,step,payload,root):
  q=read(root/'PHASE4B_COMPLETE.json')
  names=('SCIENCE_COMPLETE.json','ARCHIVE_VERIFIED.json','GITHUB_VERIFIED.json','GUARD_FINAL.json')
  if q.get('status')!='PHASE4B_COMPLETE' or set(q.get('receipts',{}))!=set(names) or any(q['receipts'][n]!=receipt4b.sha(root/n) for n in names):raise ValueError('completion receipt changed')
 def verify_final(self,step,prior):
  self.guard();verify4b.verify(self.root,self.context)
  receipt4b.commit(self.root,step,prior,artifacts=['PHASE4B_COMPLETE.json','GUARD_FINAL.json'],metadata={'design_sha256':self.core.design()},scientific_check=self._final_check)
 def check(self,step,prior):
  if step.op.startswith('queue_'):fn=self._queued_check
  elif step.op=='verify_publication':fn=self._publication_check
  elif step.op=='verify_final':fn=self._final_check
  else:raise ValueError('not a publication stage '+step.op)
  return receipt4b.read_verified(self.root,step,prior,scientific_check=fn)
OPS=frozenset({'queue_implementation','queue_pilot','queue_final_results','verify_publication','verify_final'})
def build(root,context,core):
 handler=Publication(root,context,core)
 return {name:(handler.enqueue if name.startswith('queue_') else getattr(handler,name)) for name in OPS},handler.check
