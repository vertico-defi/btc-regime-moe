"""Run the actual stage graph on isolated synthetic inputs, with a real restart."""
import json,os,signal,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import core_stage5b,fixture_initial5b,fixture_parent5b,fixture_publication5b,receipt5b,scheduler5b,stageplan5b,store5b
from context5b import Context
PRODUCTION=Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase5b_20261226T110718Z'
def main():
 ctx=Context()
 if receipt5b._scope(ROOT)!='synthetic':raise ValueError('fixture worker forbidden in production')
 parent=fixture_parent5b.FixtureParent(ROOT,ctx.guard);initial=fixture_initial5b.FixtureInitial(ROOT,ctx.guard,parent);core=core_stage5b.CoreStages(ROOT,ctx.guard,fixture_parent=(parent,fixture_parent5b.PriorKey));publication=fixture_publication5b.FixturePublication(ROOT,ctx.guard);providers=(initial,core,publication);handlers={}
 for provider in providers:
  for op,fn in provider.handlers().items():
   if op in handlers:raise ValueError('duplicate fixture handler')
   handlers[op]=fn
 expected=stageplan5b.OPS-{'rehearsal'}
 if set(handlers)!=expected:raise ValueError('incomplete connected fixture callbacks: '+str(sorted(expected-set(handlers))))
 def check(step,prior):
  owners=[p for p in providers if step.op in p.handlers()]
  if len(owners)!=1:raise ValueError('fixture stage validator identity')
  return owners[0].check(step,prior)
 event0=scheduler5b.make_event(ROOT);marker=ROOT/'SYNTHETIC_INTERRUPTED.json';seen=0
 def event(step,state):
  nonlocal seen
  event0(step,state)
  if step.op=='annual' and state in ('verified','reused'):
   seen+=1
   if seen==3 and not marker.exists():
    store5b.put_once(marker,store5b.encode({'status':'intentional_fixture_interruption','scope':'synthetic-only','after_committed_annual_accounts':3}));os.kill(os.getpid(),signal.SIGTERM)
 completed=stageplan5b.execute_fixture(PRODUCTION,ROOT,handlers=handlers,check=check,guard=ctx.guard,event=event)
 if len(completed)!=len(stageplan5b.PLAN)-1 or not marker.is_file():raise ValueError('fixture terminal inventory')
 terminal=json.loads((ROOT/'SYNTHETIC_TERMINAL.json').read_text());archive=json.loads((ROOT/'ARCHIVE_VERIFIED.json').read_text());git=json.loads((ROOT/'SYNTHETIC_GIT_VERIFIED.json').read_text())
 if terminal.get('status')!='pass_synthetic_terminal' or archive.get('status')!='pass_independent_archive_verification' or git.get('status')!='pass_local_only_git':raise ValueError('fixture end-to-end verification incomplete')
 result={'status':'pass_synthetic_scheduler','scope':'synthetic-only','stages':len(completed),'intentional_sigterm_after_annual_commits':3,'terminal_sha256':receipt5b.sha(ROOT/'SYNTHETIC_TERMINAL.json'),'archive_receipt_sha256':receipt5b.sha(ROOT/'ARCHIVE_VERIFIED.json'),'local_git_sha256':receipt5b.sha(ROOT/'SYNTHETIC_GIT_VERIFIED.json')};store5b.put_once(ROOT/'SYNTHETIC_REHEARSAL_RESULT.json',store5b.encode(result));print(json.dumps(result,sort_keys=True),flush=True)
if __name__=='__main__':main()
