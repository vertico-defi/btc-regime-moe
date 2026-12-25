"""Guarded synthetic-parent and nonconstant-return account smoke test."""
import json,sys,tempfile
from pathlib import Path
import numpy as np
import receipt5a,replay_bridge5a
from fixture_parent5a import FixtureParent
from keys5a import Key

def run(root,ctx):
 if ctx.guard() is not True:raise RuntimeError('fixture guard required')
 with tempfile.TemporaryDirectory(prefix='parent-smoke-',dir=root/'tmp') as tmp:
  p=Path(tmp);(p/'SYNTHETIC_ONLY').write_text('phase5a-synthetic-fixture-v1\n');src=root.parent/'gate_hierarchical_moe_phase4b_20261225T084552Z/phase4b_runner/src';sys.path.insert(0,str(src));old=replay_bridge5a.CLOCK_LENGTH
  try:
   replay_bridge5a.CLOCK_LENGTH=(20,20,20);parent=FixtureParent(p,ctx.guard);k=Key(1,42,43,'X1','A');v=parent.prepare_control(k)
   with np.load(p/v['account'],allow_pickle=False) as z:d=z['daily'];tr=z['trades'];expected=1.006
   if len(tr)!=1 or not np.isclose(np.prod(1+d),expected,rtol=0,atol=1e-12) or np.count_nonzero(d)!=1 or np.std(d)<=0:raise ValueError('synthetic nonconstant known-answer account mismatch')
   result={'status':'pass_synthetic_parent_smoke','trades':len(tr),'nonzero_days':int(np.count_nonzero(d)),'terminal_wealth':float(np.prod(1+d)),'limitations':'not full connected scheduler rehearsal'}
   (root/'receipts/fixture_parent_smoke.json').write_text(json.dumps(result,sort_keys=True)+'\n');print(json.dumps(result,sort_keys=True),flush=True)
  finally:replay_bridge5a.CLOCK_LENGTH=old;sys.path.remove(str(src))
