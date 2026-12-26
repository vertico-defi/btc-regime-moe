"""Preserve obsolete test evidence when unfrozen implementation changes."""
import json,os
from pathlib import Path
import fit_stage5b,initial5b,stageplan5b,store5b
def prepare(root,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('physical resource guard required')
 if (root/'DESIGN_FROZEN.json').exists():return
 test=root/'receipts/tests/RESULT.json';stage=root/'receipts/stages/tests.json'
 if not test.exists() and not stage.exists():return
 if test.is_symlink() or stage.is_symlink() or not test.is_file():raise ValueError('incomplete pre-freeze test evidence')
 if stage.exists() and not stage.is_file():raise ValueError('unsafe pre-freeze test receipt')
 old=json.loads(test.read_text());current=initial5b._sources(root)
 if old.get('source_sha256')==current:return
 late=[s.name for s in stageplan5b.PLAN if s.op not in ('authenticate','inherit','control','tests','rehearsal') and (root/'receipts/stages'/(s.name+'.json')).exists()]
 if late:raise ValueError('cannot retire tests after a later stage: '+late[0])
 files=[test]+([stage] if stage.is_file() else [])
 for p in (root/'receipts/rehearsal.json',root/'receipts/stages/rehearsal.json'):
  if p.exists() or p.is_symlink():
   if p.is_symlink() or not p.is_file():raise ValueError('unsafe pre-freeze rehearsal evidence')
   files.append(p)
 digest=fit_stage5b.bytes_sha(test);folder=root/'preservation/pre_freeze_source_revisions'/digest;entries={}
 for p in files:
  rel=p.relative_to(root).as_posix();data=p.read_bytes();dest=folder/rel;store5b.put_once(dest,data);entries[rel]=store5b.sha(data)
 value={'status':'superseded_before_design_freeze','reason':'implementation source changed; affected tests and rehearsal must be rerun','preserved_files':entries,'old_test_sha256':digest,'new_source_sha256':current}
 store5b.put_once(folder/'REVISION.json',store5b.encode(value))
 for p in files:
  if fit_stage5b.bytes_sha(p)!=entries[p.relative_to(root).as_posix()]:raise ValueError('pre-freeze evidence changed during preservation')
  p.unlink()
  fd=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(fd)
  finally:os.close(fd)
 print(json.dumps({'stage':'pre_freeze_source_revision','preserved_test_sha256':digest,'affected_evidence':len(files)},sort_keys=True),flush=True)
