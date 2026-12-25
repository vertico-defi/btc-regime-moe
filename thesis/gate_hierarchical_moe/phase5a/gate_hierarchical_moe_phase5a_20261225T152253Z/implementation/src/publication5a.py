"""Publication-only recovery. Does not fit, score or replay scientific work."""
import json
from pathlib import Path
import audit_stage5a,publish5a,stageplan5a,verify5a

def publish_only(root,ctx):
 root=Path(root).resolve()
 if ctx.guard() is not True:raise RuntimeError('verified guard required')
 for name in ('SCIENCE_COMPLETE.json','ARCHIVE_VERIFIED.json'):
  path=root/name
  if not path.is_file() or path.is_symlink() or json.loads(path.read_text()).get('status')!='pass':raise ValueError('verified scientific/archive evidence required: '+name)
 # This audit checks the immutable dependency chain and artifact bytes against
 # the previously scientifically validated SCIENCE_COMPLETE inventory. It
 # never opens E labels or reruns a fit, replay or bootstrap.
 prior=audit_stage5a.preceding(root,'verify_publication')
 for stage in publish5a.STAGES:
  if publish5a.attempt(root,stage,guard_check=ctx.guard) is None:return {'status':'SCIENCE_COMPLETE_PUBLICATION_PENDING','stage':stage}
 publish5a.verify_all(root,guard_check=ctx.guard)
 import handlers5a
 handlers,check=handlers5a.build(root,ctx)
 pub=next(s for s in stageplan5a.PLAN if s.op=='verify_publication')
 digest=audit_stage5a.check(root,pub,prior)
 if digest is None:
  handlers['verify_publication'](pub,prior);digest=audit_stage5a.check(root,pub,prior)
 if not isinstance(digest,str) or len(digest)!=64:raise ValueError('publication stage receipt missing')
 prior[pub.name]=digest
 final=next(s for s in stageplan5a.PLAN if s.op=='verify_final')
 if check(final,prior) is None:handlers['verify_final'](final,prior)
 if check(final,prior) is None:raise ValueError('final stage receipt missing')
 return json.loads((root/'PHASE4B_COMPLETE.json').read_text())
