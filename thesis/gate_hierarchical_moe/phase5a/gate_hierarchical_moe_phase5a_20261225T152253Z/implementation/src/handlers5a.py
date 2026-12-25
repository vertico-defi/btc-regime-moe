"""Bind all registered production handlers; fail closed if any are absent."""
import importlib,importlib.util,json,os,subprocess,tempfile
from pathlib import Path
import hmmfit5a,stageplan5a

MODULES=('initial_stage5a','core5a','core_stage5a','pilot5a','recovery5a','config5a','evaluation_stage5a','review_stage5a','publication_stage5a','freeze5a','rehearsal5a')
def require_complete():
 missing=[n for n in MODULES if importlib.util.find_spec(n) is None]
 if missing:raise RuntimeError('missing connected Phase 5A implementations: '+', '.join(missing))
 for name in MODULES:importlib.import_module(name)
 return True

def build_kernel(root,guard):
 if guard() is not True:raise RuntimeError('kernel build requires resource guard')
 source=root/'phase5a_runner/src/hmm_kernel5a.c';folder=root/'phase5a_runner/bin';folder.mkdir(mode=0o700,parents=True,exist_ok=True);target=folder/'hmm_kernel5a.so';receipt=folder/'KERNEL_BUILD.json'
 if source.is_symlink() or source.resolve()!=source or not source.is_file() or folder.resolve()!=folder or target.is_symlink() or receipt.is_symlink():raise ValueError('unsafe kernel build path')
 flags=['-std=c11','-O2','-fPIC','-shared','-fno-fast-math','-ffp-contract=off'];compiler=subprocess.check_output(['cc','--version'],text=True,timeout=10).splitlines()[0];source_sha=hmmfit5a.sha(source)
 if receipt.exists():
  meta=json.loads(receipt.read_text())
  if meta.get('source_sha256')!=source_sha or meta.get('flags')!=flags or meta.get('compiler')!=compiler or not target.is_file() or meta.get('binary_sha256')!=hmmfit5a.sha(target):raise ValueError('compiled HMM kernel identity changed')
  return target
 if target.exists():raise ValueError('uncommitted compiled HMM binary requires preservation')
 fd,tmp=tempfile.mkstemp(dir=folder,prefix='.kernel-',suffix='.so');os.close(fd);os.unlink(tmp)
 try:
  subprocess.run(['cc',*flags,str(source),'-o',tmp,'-lm'],check=True,timeout=120)
  with open(tmp,'rb') as f:os.fsync(f.fileno())
  os.link(tmp,target)
 finally:Path(tmp).unlink(missing_ok=True)
 meta={'source_sha256':source_sha,'flags':flags,'compiler':compiler,'binary_sha256':hmmfit5a.sha(target)};hmmfit5a._write_once(receipt,(json.dumps(meta,sort_keys=True)+'\n').encode());return target

def build(root,ctx):
 require_complete();root=Path(root).resolve(strict=True)
 if ctx.guard() is not True:raise RuntimeError('protected worker required')
 import initial_stage5a,core5a,core_stage5a,pilot5a,recovery5a,config5a,evaluation_stage5a,review_stage5a,publication_stage5a,freeze5a,rehearsal5a
 lib=build_kernel(root,ctx.guard);core=core5a.Core(root,ctx.guard);initial=initial_stage5a.Initial(root,ctx.guard);steps=core_stage5a.Stages(root,ctx.guard,core,lib);pilot=pilot5a.Pilot(root,ctx.guard,core);recovery=recovery5a.Recovery(root,ctx.guard,core,lib,pilot);config=config5a.Config(root,ctx.guard,core,recovery);evaluation=evaluation_stage5a.Evaluation(root,ctx.guard,core,initial,steps);review=review_stage5a.Review(root,ctx,core);publication=publication_stage5a.Publication(root,ctx,core);freeze=freeze5a.Freeze(root,ctx,lib);rehearsal=rehearsal5a.Rehearsal(root,ctx,lib)
 callbacks={'authenticate':initial.authenticate,'inherit':initial.inherit,'control':initial.control,'rehearsal':rehearsal.run,'freeze':freeze.run,'hmm':steps.hmm,'rank':steps.rank,'gate':steps.gate,'forecast':steps.forecast,'pilot':pilot.run,'recovery':recovery.run,'config':config.run,'annual':steps.annual,'verify_all_annual':evaluation.verify_all_annual,'score':evaluation.score,'diagnostics':evaluation.diagnostics,'analysis':evaluation.analysis,'report':review.report,'science':review.science,'archive':review.archive,'verify_archive':review.verify_archive,'queue_implementation':publication.enqueue,'queue_pilot':publication.enqueue,'queue_final_results':publication.enqueue,'verify_publication':publication.verify_publication,'verify_final':publication.verify_final}
 if set(callbacks)!=stageplan5a.OPS:raise RuntimeError('stage handler inventory mismatch')
 def check(step,prior):
  if step.op in ('authenticate','inherit','control'):return initial.check(step,prior)
  if step.op=='rehearsal':return rehearsal.check(step,prior)
  if step.op=='freeze':return __import__('receipt5a').read_verified(root,step,prior,scientific_check=freeze.validate)
  if step.op in ('hmm','rank','gate','forecast','annual'):return steps.check(step,prior)
  if step.op=='pilot':return __import__('receipt5a').read_verified(root,step,prior,scientific_check=pilot.validate)
  if step.op=='recovery':return __import__('receipt5a').read_verified(root,step,prior,scientific_check=recovery.validate)
  if step.op=='config':return __import__('receipt5a').read_verified(root,step,prior,scientific_check=config.validate)
  if step.op in ('verify_all_annual','score','diagnostics','analysis'):return evaluation.check(step,prior)
  if step.op in ('report','science','archive','verify_archive'):return review.check(step,prior)
  return publication.check(step,prior)
 ctx.stage_check=check
 return callbacks,check
