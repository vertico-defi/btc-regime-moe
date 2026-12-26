"""Non-blocking milestone queue and final verified remote acceptance."""
import json,queue,threading,time
from pathlib import Path
import fit_stage5b,publish5b,receipt5b,store5b,verify5b
OPS=frozenset(('queue_implementation','queue_pilot','queue_final_results','verify_publication','verify_final'))
def _read(p):
 p=Path(p).absolute()
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing publication evidence')
 return json.loads(p.read_text())
class Publication:
 def __init__(self,root,context,core):
  self.root=Path(root).resolve(strict=True);self.context=context;self.core=core;self.jobs=None;self.thread=None
  for stage in publish5b.STAGES:
   if (self.root/'publication/queue'/f'{stage}.json').is_file() and not (self.root/'publication/receipts'/f'{stage}.json').is_file():self._submit(stage)
 def _guard(self):
  if self.context.guard() is not True:raise RuntimeError('lost resource guard')
 def _request(self,stage):
  self._guard();self.core.fits._verify_design();v={'schema':'phase5b-publication-request-v1','stage':stage,'design_sha256':self.core.fits.design_sha}
  if stage in ('pilot','final_results'):v.update(pilot_sha256=fit_stage5b.bytes_sha(self.root/'pilot/INTEGRATED_VERIFIED.json'),recovery_sha256=fit_stage5b.bytes_sha(self.root/'pilot/RECOVERY_VERIFIED.json'))
  if stage=='final_results':v.update(science_sha256=fit_stage5b.bytes_sha(self.root/'SCIENCE_COMPLETE.json'),archive_receipt_sha256=fit_stage5b.bytes_sha(self.root/'ARCHIVE_VERIFIED.json'))
  return v
 def _background(self):
  while True:
   stage=self.jobs.get()
   try:
    if stage is None:return
    try:publish5b.attempt(self.root,stage,guard_check=self.context.guard)
    except Exception as exc:print('publication background error',stage,type(exc).__name__,str(exc)[:300],flush=True)
   finally:self.jobs.task_done()
 def _submit(self,stage):
  if self.thread is None:
   self.jobs=queue.Queue();self.thread=threading.Thread(target=self._background,name='phase5b-publication',daemon=True);self.thread.start()
  self.jobs.put(stage)
 def _queued_check(self,step,payload,root):
  stage=step.op.removeprefix('queue_')
  if _read(root/'publication/queue'/f'{stage}.json')!=self._request(stage):raise ValueError('publication request changed')
 def enqueue(self,step,prior):
  stage=step.op.removeprefix('queue_')
  if stage not in publish5b.STAGES:raise ValueError('unknown publication stage')
  target=self.root/'publication/queue'/f'{stage}.json';store5b.put_once(target,store5b.encode(self._request(stage)));receipt5b.commit(self.root,step,prior,artifacts=[str(target.relative_to(self.root))],metadata={'stage':stage},scientific_check=self._queued_check);self._submit(stage)
 def _publication_check(self,step,payload,root):
  q=_read(root/'GITHUB_VERIFIED.json')
  if q.get('status')!='pass' or q.get('branch')!='main' or set(q.get('milestones',{}))!=set(publish5b.STAGES):raise ValueError('GitHub milestone verification missing')
  publish5b.verify_all(root,guard_check=self.context.guard,readonly=True)
 def verify_publication(self,step,prior):
  self._guard()
  if self.jobs is not None:self.jobs.join()
  wait=30
  while True:
   self._guard();pending=None
   for stage in publish5b.STAGES:
    if publish5b.attempt(self.root,stage,guard_check=self.context.guard) is None:pending=stage;break
   if pending is None:break
   from scheduler5b import _status
   _status(self.root,{'phase':'SCIENCE_COMPLETE_PUBLICATION_PENDING','stage':pending,'reason':'publication retry pending; verified science and archive preserved'})
   print('publication pending; retry in',wait,'seconds:',pending,flush=True);time.sleep(wait);wait=min(300,wait*2)
  publish5b.verify_all(self.root,guard_check=self.context.guard);receipt5b.commit(self.root,step,prior,artifacts=['GITHUB_VERIFIED.json'],metadata={'stage':'verified_remote_publication'},scientific_check=self._publication_check)
 def _final_check(self,step,payload,root):
  q=_read(root/'PHASE5B_COMPLETE.json');names=('SCIENCE_COMPLETE.json','ARCHIVE_VERIFIED.json','GITHUB_VERIFIED.json','GUARD_FINAL.json')
  if q.get('status')!='PHASE5B_COMPLETE' or set(q.get('receipts',{}))!=set(names) or any(q['receipts'][n]!=fit_stage5b.bytes_sha(root/n) for n in names):raise ValueError('completion receipt changed')
 def verify_final(self,step,prior):
  self._guard();result=verify5b.verify(self.root,self.context.guard);sample=result['guard_sample'];path=self.root/'GUARD_FINAL.json'
  if path.exists():
   old=_read(path)
   if old.get('status')!='pass_operational_protection' or old.get('sample',{}).get('alerts') or old.get('sample',{}).get('warnings'):raise ValueError('existing final guard evidence invalid')
  else:store5b.put_once(path,store5b.encode({'status':'pass_operational_protection','scope':'OS service identity and panel mtime only; no live observations read','sample':sample}))
  names=('SCIENCE_COMPLETE.json','ARCHIVE_VERIFIED.json','GITHUB_VERIFIED.json','GUARD_FINAL.json');value={'status':'PHASE5B_COMPLETE','design_sha256':result['design_sha256'],'receipts':{n:fit_stage5b.bytes_sha(self.root/n) for n in names}};store5b.put_once(self.root/'PHASE5B_COMPLETE.json',store5b.encode(value));receipt5b.commit(self.root,step,prior,artifacts=['PHASE5B_COMPLETE.json','GUARD_FINAL.json'],metadata={'stage':'final_verified_acceptance'},scientific_check=self._final_check)
 def check(self,step,prior):
  if step.op.startswith('queue_'):fn=self._queued_check
  elif step.op=='verify_publication':fn=self._publication_check
  elif step.op=='verify_final':fn=self._final_check
  else:raise ValueError('unknown publication stage')
  return receipt5b.read_verified(self.root,step,prior,scientific_check=fn)
 def handlers(self):return {op:(self.enqueue if op.startswith('queue_') else getattr(self,op)) for op in OPS}
