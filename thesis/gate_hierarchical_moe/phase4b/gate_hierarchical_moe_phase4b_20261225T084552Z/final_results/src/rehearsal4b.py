"""Connected, source-pinned, synthetic-only scheduler rehearsal.

The fixture calls actual model, checkpoint, forecast, replay, statistical,
report, archive and scoped-publication primitives. All outputs live beneath a
marked temporary child of this run. No fixture output is a production receipt.
"""
import hashlib,json,os,shutil,tempfile
from pathlib import Path
from types import SimpleNamespace
import archive4b,receipt4b,stageplan,tests_evidence4b

SCHEMA='phase4b-connected-rehearsal-v1'
REL='receipts/rehearsal/REHEARSAL_VERIFIED.json'
def _root(root):
 p=Path(root).resolve(strict=True);expected=(Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase4b_20261225T084552Z').resolve(strict=True)
 if p!=expected or receipt4b._scope(p)!='production':raise ValueError('rehearsal must be launched from actual Phase 4B run')
 return p

def _read(p):
 p=Path(p)
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe rehearsal evidence')
 return json.loads(p.read_bytes())

def _source(root):
 files,launcher=tests_evidence4b.inventory(root)
 return {'files':files,'launcher_sha256':launcher}

def verify(root):
 """Independently verify isolated fixture artifact and complete receipt chain."""
 root=_root(root);proof_path=root/REL;r=_read(proof_path)
 if (r.get('schema')!=SCHEMA or r.get('status')!='pass' or r.get('scope')!='synthetic-only'
     or r.get('source')!=_source(root) or r.get('tests_sha256')!=tests_evidence4b.verify(root)['sha256']):raise ValueError('stale or foreign rehearsal evidence')
 rel=r.get('fixture_root');q=Path(rel) if isinstance(rel,str) else Path('/')
 if q.is_absolute() or '..' in q.parts:raise ValueError('unsafe rehearsal path')
 fixture=root/q
 if fixture.resolve()!=fixture or root/'tmp' not in fixture.parents or receipt4b._scope(fixture)!='synthetic':raise ValueError('unsafe rehearsal fixture')
 if (root/'DESIGN_FROZEN.json').exists() and fixture==root:raise ValueError('fixture aliases production')
 steps=[s for s in stageplan.PLAN if s.op!='rehearsal'];want={s.name for s in steps}
 if set(r.get('steps',{}))!=want or len(want)!=len(steps):raise ValueError('incomplete rehearsal stage registry')
 prior={}
 for step in steps:
  stage_path=receipt4b._receipt(fixture,step);data=_read(stage_path);digest=receipt4b.sha(stage_path)
  if digest!=r['steps'][step.name] or data.get('scope')!='synthetic' or data.get('step')!=step.name or data.get('protocol_sha256')!=receipt4b.PROTOCOL or data.get('dependencies')!=prior:raise ValueError('synthetic stage chain mismatch '+step.name)
  for name,item in data.get('artifacts',{}).items():
   p=receipt4b._path(fixture,name)
   if p.stat().st_size!=item['bytes'] or receipt4b.sha(p)!=item['sha256']:raise ValueError('synthetic artifact changed '+name)
  prior[step.name]=digest
 terminal=_read(fixture/'SYNTHETIC_TERMINAL.json');report=_read(fixture/'REPORT_VERIFIED.json');archive=_read(fixture/'ARCHIVE_VERIFIED.json');git=_read(fixture/'publication/synthetic_git_receipt.json')
 if (terminal.get('status')!='pass_synthetic_terminal' or terminal.get('scope')!='synthetic-only' or report.get('status')!='pass' or report.get('synthetic_only') is not True
     or report.get('counts')!={'annual_accounts':108,'linked_accounts':36,'daily':39456,'contrasts':20,'intervals':60}
     or archive.get('status')!='pass' or archive.get('sha256')!=receipt4b.sha(fixture/archive4b.NAME)
     or archive.get('members')!=archive4b.verify_zip(fixture/archive4b.NAME) or archive.get('independent',{}).get('network_isolated') is not True
     or git.get('status')!='pass' or git.get('network_isolated') is not True or git.get('scope')!='synthetic-only'):
  raise ValueError('synthetic terminal artifacts incomplete')
 actual={'terminal':receipt4b.sha(fixture/'SYNTHETIC_TERMINAL.json'),'report':receipt4b.sha(fixture/'REPORT_VERIFIED.json'),'archive':receipt4b.sha(fixture/'ARCHIVE_VERIFIED.json'),'git':receipt4b.sha(fixture/'publication/synthetic_git_receipt.json')}
 if r.get('terminal_artifacts')!=actual:raise ValueError('synthetic final evidence changed')
 return {'path':REL,'sha256':receipt4b.sha(proof_path),'fixture_root':rel,'steps':len(steps)}

def run(root,context):
 root=_root(root)
 if context.guard() is not True:raise RuntimeError('protected supervisor required for rehearsal')
 if (root/REL).exists():return verify(root)
 if (root/'DESIGN_FROZEN.json').exists():raise ValueError('cannot add rehearsal after design freeze')
 tests=tests_evidence4b.run(root,context.guard);source=_source(root)
 fixture=Path(tempfile.mkdtemp(prefix='connected-rehearsal-',dir=root/'tmp')).resolve()
 (fixture/'SYNTHETIC_ONLY').write_text('phase4b-synthetic-fixture-v1\n')
 for name in ('logs','tmp','receipts'):(fixture/name).mkdir(mode=0o700)
 shutil.copyfile(root/'PROTOCOL.md',fixture/'PROTOCOL.md');shutil.copyfile(root/'space_budget.json',fixture/'space_budget.json')
 (fixture/'phase4b_runner').mkdir(mode=0o700);shutil.copyfile(root/'phase4b_runner/launch.sh',fixture/'phase4b_runner/launch.sh')
 shutil.copytree(root/'phase4b_runner/src',fixture/'phase4b_runner/src',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
 from fixture_parent4b import FixtureParent
 from fixture_initial4b import FixtureInitial
 from fixture_lifecycle4b import FixtureLifecycle
 from fixture_evaluation4b import FixtureEvaluation
 from core_stage_handlers4b import Core
 import fixture_review4b,fixture_publication4b,replay_bridge
 c=SimpleNamespace(guard=context.guard);parent=FixtureParent(fixture,c.guard);core=Core(fixture,c,fixture_parent=parent)
 initial=FixtureInitial(fixture,c,parent);life=FixtureLifecycle(fixture,c,core);evaluation=FixtureEvaluation(fixture,c,core,initial)
 ih={x:getattr(initial,x) for x in ('authenticate','inherit','diagonal_control')}
 ch={x:getattr(core,x) for x in ('gate','forecast','annual')}
 lh={x:getattr(life,x) for x in ('freeze','pilot','recovery','config')}
 eh={x:getattr(evaluation,x) for x in ('verify_all_annual','score','diagnostics','analysis')}
 rh,rc=fixture_review4b.build(fixture,c,core,evaluation);ph,pc=fixture_publication4b.build(fixture,c,core)
 handlers={**ih,**ch,**lh,**eh,**rh,**ph}
 validators={**dict.fromkeys(ih,initial.check),**dict.fromkeys(ch,core.check),**dict.fromkeys(lh,life.check),**dict.fromkeys(eh,evaluation.check),**dict.fromkeys(rh,rc),**dict.fromkeys(ph,pc)}
 def check(step,prior):return validators[step.op](step,prior)
 c.stage_check=check
 def event(step,state):
  print(json.dumps({'scope':'synthetic-only','stage':step.name,'state':state},sort_keys=True),flush=True)
 previous=replay_bridge.CLOCK_LENGTH
 try:
  # This override applies only to this private synthetic worker and is restored
  # even on interruption; all annual grid and state logic remains the real code.
  replay_bridge.CLOCK_LENGTH=(20,20,20)
  completed=stageplan.execute_fixture(root,fixture,handlers=handlers,check=check,guard=context.guard,event=event)
 finally:replay_bridge.CLOCK_LENGTH=previous
 if _source(root)!=source or tests_evidence4b.verify(root)['sha256']!=tests['sha256']:raise ValueError('source changed during connected rehearsal')
 from initial_stage_handlers4b import once
 terminal={'terminal':receipt4b.sha(fixture/'SYNTHETIC_TERMINAL.json'),'report':receipt4b.sha(fixture/'REPORT_VERIFIED.json'),'archive':receipt4b.sha(fixture/'ARCHIVE_VERIFIED.json'),'git':receipt4b.sha(fixture/'publication/synthetic_git_receipt.json')}
 once(root/REL,{'schema':SCHEMA,'status':'pass','scope':'synthetic-only','fixture_root':str(fixture.relative_to(root)),'source':source,'tests_sha256':tests['sha256'],'steps':completed,'terminal_artifacts':terminal})
 return verify(root)
