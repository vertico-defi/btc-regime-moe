"""Source-pinned connected synthetic scheduler rehearsal, isolated from science."""
import hashlib,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
from types import SimpleNamespace
import archive5a,freeze5a,hmmfit5a,receipt5a,stageplan5a

REL='receipts/rehearsal/REHEARSAL_VERIFIED.json'
def _read(p):
 p=Path(p)
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing rehearsal evidence')
 return json.loads(p.read_bytes())
def verify(root):
 root=Path(root).resolve(strict=True);path=root/REL;r=_read(path)
 if r.get('status')!='pass' or r.get('scope')!='synthetic-only' or r.get('source')!=freeze5a.source_inventory(root):raise ValueError('stale or foreign synthetic rehearsal')
 tests=root/'receipts/rehearsal/TESTS_VERIFIED.json'
 if r.get('tests_sha256')!=receipt5a.sha(tests) or _read(tests).get('source')!=r['source']:raise ValueError('source-pinned test evidence changed')
 rel=r.get('fixture_root');q=Path(rel) if isinstance(rel,str) else Path('/')
 if q.is_absolute() or '..' in q.parts:raise ValueError('unsafe fixture path')
 fixture=root/q
 if fixture.resolve()!=fixture or root/'tmp' not in fixture.parents or receipt5a._scope(fixture)!='synthetic':raise ValueError('unsafe synthetic fixture')
 steps=[s for s in stageplan5a.PLAN if s.op!='rehearsal'];want={s.name for s in steps}
 if set(r.get('steps',{}))!=want or len(want)!=len(steps):raise ValueError('incomplete synthetic stage registry')
 prior={}
 for step in steps:
  p=receipt5a._receipt(fixture,step);data=_read(p);digest=receipt5a.sha(p)
  if digest!=r['steps'][step.name] or data.get('scope')!='synthetic' or data.get('step')!=step.name or data.get('protocol_sha256')!=receipt5a.PROTOCOL or data.get('dependencies')!=prior:raise ValueError('synthetic stage chain mismatch '+step.name)
  for name,item in data.get('artifacts',{}).items():
   target=receipt5a._path(fixture,name)
   if target.stat().st_size!=item['bytes'] or receipt5a.sha(target)!=item['sha256']:raise ValueError('synthetic artifact changed '+name)
  prior[step.name]=digest
 terminal=_read(fixture/'SYNTHETIC_TERMINAL.json');report=_read(fixture/'REPORT_VERIFIED.json');archive=_read(fixture/'ARCHIVE_VERIFIED.json');git=_read(fixture/'publication/synthetic_git_receipt.json')
 if terminal.get('status')!='pass_synthetic_terminal' or terminal.get('scope')!='synthetic-only' or report.get('status')!='pass' or report.get('synthetic_only') is not True or archive.get('status')!='pass' or archive.get('sha256')!=receipt5a.sha(fixture/archive5a.NAME) or archive.get('members')!=archive5a.verify_zip(fixture/archive5a.NAME) or archive.get('independent',{}).get('network_isolated') is not True or git.get('status')!='pass' or git.get('network_isolated') is not True:raise ValueError('synthetic terminal artifacts incomplete')
 artifacts={'terminal':receipt5a.sha(fixture/'SYNTHETIC_TERMINAL.json'),'report':receipt5a.sha(fixture/'REPORT_VERIFIED.json'),'archive':receipt5a.sha(fixture/'ARCHIVE_VERIFIED.json'),'git':receipt5a.sha(fixture/'publication/synthetic_git_receipt.json')}
 if r.get('terminal_artifacts')!=artifacts:raise ValueError('synthetic final evidence changed')
 return {'path':REL,'sha256':receipt5a.sha(path),'fixture_root':rel,'steps':len(steps)}

def prepare(root,ctx,library):
 root=Path(root).resolve(strict=True)
 if ctx.guard() is not True:raise RuntimeError('rehearsal requires physical guard')
 if (root/REL).exists():return verify(root)
 if (root/'DESIGN_FROZEN.json').exists():raise ValueError('cannot add rehearsal after design freeze')
 source=freeze5a.source_inventory(root);folder=root/'receipts/rehearsal';folder.mkdir(parents=True,mode=0o700,exist_ok=True);testlog=folder/'unit_tests.log';testreceipt=folder/'TESTS_VERIFIED.json'
 if testreceipt.exists():
  old=_read(testreceipt)
  if old.get('source')!=source or old.get('log_sha256')!=receipt5a.sha(testlog):raise ValueError('stale source-pinned tests; preserve them before retry')
 else:
  command=[sys.executable,'-I','-B','-m','unittest','discover','-s',str(root/'phase5a_runner/src'),'-p','test_*5a.py','-v'];p=subprocess.run(command,cwd=root,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=900)
  if p.returncode:raise RuntimeError('source-pinned synthetic tests failed:\n'+p.stdout.decode(errors='replace')[-10000:])
  text=p.stdout.decode(errors='replace')
  if ' skipped=' in text or '\nOK (skipped' in text or '\nOK\n' not in text:raise ValueError('test suite skipped or incomplete')
  hmmfit5a._write_once(testlog,p.stdout);item={'status':'pass','scope':'synthetic-only','source':source,'log_sha256':receipt5a.sha(testlog)};hmmfit5a._write_once(testreceipt,(json.dumps(item,sort_keys=True)+'\n').encode())
 fixture=Path(tempfile.mkdtemp(prefix='connected-rehearsal-',dir=root/'tmp')).resolve();(fixture/'SYNTHETIC_ONLY').write_text('phase5a-synthetic-fixture-v1\n')
 for n in ('logs','tmp','receipts','review','staging'):(fixture/n).mkdir(mode=0o700)
 shutil.copyfile(root/'PROTOCOL.md',fixture/'PROTOCOL.md');shutil.copyfile(root/'space_budget.json',fixture/'space_budget.json');(fixture/'phase5a_runner').mkdir(mode=0o700);shutil.copyfile(root/'phase5a_runner/launch.sh',fixture/'phase5a_runner/launch.sh');shutil.copytree(root/'phase5a_runner/src',fixture/'phase5a_runner/src',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 if freeze5a.source_inventory(fixture)!=source:raise ValueError('fixture source snapshot differs')
 parent_src=root.parent/'gate_hierarchical_moe_phase4b_20261225T084552Z/phase4b_runner/src';sys.path.insert(0,str(parent_src))
 try:
  import core5a,core_stage5a,fixture_parent5a,fixture_initial5a,fixture_lifecycle5a,fixture_evaluation5a,fixture_review5a,fixture_publication5a,replay_bridge5a
  parent=fixture_parent5a.FixtureParent(fixture,ctx.guard);core=core5a.Core(fixture,ctx.guard,fixture_parent=parent);initial=fixture_initial5a.Initial(fixture,ctx.guard,parent);life=fixture_lifecycle5a.Lifecycle(fixture,ctx,core,library);stages=core_stage5a.Stages(fixture,ctx.guard,core,library);evaluation=fixture_evaluation5a.FixtureEvaluation(fixture,ctx.guard,core,initial,stages);review=fixture_review5a.FixtureReview(fixture,ctx,core);publication=fixture_publication5a.FixturePublication(fixture,ctx,core)
  handlers={'authenticate':initial.authenticate,'inherit':initial.inherit,'control':initial.control,'freeze':life.freeze,'hmm':stages.hmm,'rank':stages.rank,'gate':stages.gate,'forecast':stages.forecast,'pilot':life.pilot,'recovery':life.recovery,'config':life.config,'annual':stages.annual,'verify_all_annual':evaluation.verify_all_annual,'score':evaluation.score,'diagnostics':evaluation.diagnostics,'analysis':evaluation.analysis,'report':review.report,'science':review.science,'archive':review.archive,'verify_archive':review.verify_archive,'queue_implementation':publication.enqueue,'queue_pilot':publication.enqueue,'queue_final_results':publication.enqueue,'verify_publication':publication.verify_publication,'verify_final':publication.verify_final}
  def check(step,prior):
   if step.op in ('authenticate','inherit','control'):return initial.check(step,prior)
   if step.op in ('freeze','pilot','recovery','config'):return life.check(step,prior)
   if step.op in ('hmm','rank','gate','forecast','annual'):return stages.check(step,prior)
   if step.op in ('verify_all_annual','score','diagnostics','analysis'):return evaluation.check(step,prior)
   if step.op in ('report','science','archive','verify_archive'):return review.check(step,prior)
   return publication.check(step,prior)
  previous_check=getattr(ctx,'stage_check',None);ctx.stage_check=check;old_clock=replay_bridge5a.CLOCK_LENGTH
  try:
   replay_bridge5a.CLOCK_LENGTH=(20,20,20)
   def event(step,state):print(json.dumps({'scope':'synthetic-only','stage':step.name,'state':state},sort_keys=True),flush=True)
   completed=stageplan5a.execute_fixture(root,fixture,handlers=handlers,check=check,guard=ctx.guard,event=event)
  finally:
   replay_bridge5a.CLOCK_LENGTH=old_clock
   if previous_check is None:del ctx.stage_check
   else:ctx.stage_check=previous_check
 finally:sys.path.remove(str(parent_src))
 if freeze5a.source_inventory(root)!=source or _read(testreceipt)['source']!=source:raise ValueError('source changed during rehearsal')
 artifacts={'terminal':receipt5a.sha(fixture/'SYNTHETIC_TERMINAL.json'),'report':receipt5a.sha(fixture/'REPORT_VERIFIED.json'),'archive':receipt5a.sha(fixture/'ARCHIVE_VERIFIED.json'),'git':receipt5a.sha(fixture/'publication/synthetic_git_receipt.json')}
 result={'status':'pass','scope':'synthetic-only','fixture_root':str(fixture.relative_to(root)),'source':source,'tests_sha256':receipt5a.sha(testreceipt),'steps':completed,'terminal_artifacts':artifacts};hmmfit5a._write_once(root/REL,(json.dumps(result,sort_keys=True,allow_nan=False)+'\n').encode());return verify(root)

class Rehearsal:
 def __init__(self,root,ctx,library):self.root=Path(root).resolve(strict=True);self.ctx=ctx;self.library=Path(library)
 def validate(self,step,payload,root):
  result=verify(root)
  if payload['artifacts'].get(result['path'],{}).get('sha256')!=result['sha256']:raise ValueError('rehearsal receipt binding')
 def run(self,step,prior):
  proof=prepare(self.root,self.ctx,self.library);receipt5a.commit(self.root,step,prior,artifacts=[proof['path'],'receipts/rehearsal/TESTS_VERIFIED.json','receipts/rehearsal/unit_tests.log'],metadata={'scope':'synthetic-only'},scientific_check=self.validate)
 def check(self,step,prior):return receipt5a.read_verified(self.root,step,prior,scientific_check=self.validate)
