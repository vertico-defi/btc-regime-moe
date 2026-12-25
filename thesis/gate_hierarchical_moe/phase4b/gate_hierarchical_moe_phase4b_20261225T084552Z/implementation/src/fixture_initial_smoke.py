"""Synthetic-only initial/diagonal/freeze integration smoke, not rehearsal."""
import os,shutil,sys,tempfile
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parent))
import torch,replay_bridge,stageplan,receipt4b
from fixture_parent4b import FixtureParent
from fixture_initial4b import FixtureInitial
from fixture_lifecycle4b import FixtureLifecycle
from core_stage_handlers4b import Core

def run():
 production=Path(__file__).resolve().parents[2];pid=int(os.environ.get('PHASE4A_GUARD_PID','0'))
 def guard():return pid>0 and os.getppid()==pid
 if not guard():raise RuntimeError('real guard required')
 torch.set_num_threads(1);torch.use_deterministic_algorithms(True);previous=replay_bridge.CLOCK_LENGTH
 with tempfile.TemporaryDirectory(prefix='initial-smoke-',dir=production/'tmp') as td:
  root=Path(td).resolve();(root/'SYNTHETIC_ONLY').write_text('phase4b-synthetic-fixture-v1\n')
  for n in ('logs','tmp','receipts'):(root/n).mkdir()
  shutil.copyfile(production/'PROTOCOL.md',root/'PROTOCOL.md');shutil.copyfile(production/'space_budget.json',root/'space_budget.json')
  (root/'phase4b_runner').mkdir();shutil.copyfile(production/'phase4b_runner/launch.sh',root/'phase4b_runner/launch.sh')
  shutil.copytree(production/'phase4b_runner/src',root/'phase4b_runner/src',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
  try:
   replay_bridge.CLOCK_LENGTH=(20,20,20);ctx=SimpleNamespace(guard=guard);parent=FixtureParent(root,guard);core=Core(root,ctx,fixture_parent=parent);initial=FixtureInitial(root,ctx,parent);life=FixtureLifecycle(root,ctx,core);prior={}
   for s in stageplan.PLAN:
    if s.op not in ('authenticate','inherit','diagonal_control','freeze'):continue
    h=life if s.op=='freeze' else initial;getattr(h,s.op)(s,prior);prior[s.name]=h.check(s,prior)
    if s.op=='freeze':break
   if len(prior)!=39 or not core.design():raise ValueError('initial/freeze synthetic stage count')
   print({'scope':'synthetic-only','inherited_accounts':36,'stages':len(prior),'freeze_sha256':receipt4b.sha(root/'DESIGN_FROZEN.json')},flush=True)
  finally:replay_bridge.CLOCK_LENGTH=previous
if __name__=='__main__':run()
