"""Revalidate completed science or retry only publication, never fit or replay."""
import json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
sys.path[:0]=[str(HERE),str(ROOT/'phase5a_runner/src')]
from worker5a import Context
import bootstrap5a,verify_candidate5a,publish_candidate5a
if len(sys.argv)!=2 or sys.argv[1] not in ('verify','resume','publish-only'):raise ValueError('unsupported successor operation')
ctx=Context();bootstrap5a.check(ROOT)
for name in ('SCIENCE_COMPLETE.json','ARCHIVE_VERIFIED.json','PHASE5A_COMPLETE.json'):
 p=ROOT/name
 if p.is_symlink() or not p.is_file():raise ValueError('completed original scientific generation required: '+name)
if sys.argv[1]=='publish-only':
 for stage in publish_candidate5a.STAGES:
  if publish_candidate5a.attempt(ROOT,stage,guard_check=ctx.guard) is None:raise RuntimeError('publication pending: '+stage)
result=verify_candidate5a.verify(ROOT,ctx)
print(json.dumps({'status':'pass_successor_verification','operation':sys.argv[1],'original_completion_status':result.get('status'),'scientific_work_repeated':False},sort_keys=True),flush=True)
