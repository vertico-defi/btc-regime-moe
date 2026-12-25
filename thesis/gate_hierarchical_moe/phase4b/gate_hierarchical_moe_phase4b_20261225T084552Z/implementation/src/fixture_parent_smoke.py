"""One-key synthetic smoke of the shared production fit/forecast/replay primitives.

This is not the connected scheduler rehearsal or production evidence.
"""
import os,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import torch,replay_bridge
from cross_keys import Key
from fixture_parent4b import FixtureParent
import model_stage4b,account_stage4b

def run():
 production=Path(__file__).resolve().parents[2]
 supervisor=int(os.environ.get('PHASE4A_GUARD_PID','0'))
 def guard():return supervisor>0 and os.getppid()==supervisor
 if not guard():raise RuntimeError('real resource guard required')
 torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
 previous=replay_bridge.CLOCK_LENGTH
 with tempfile.TemporaryDirectory(prefix='fixture-parent-smoke-',dir=production/'tmp') as td:
  root=Path(td).resolve();(root/'SYNTHETIC_ONLY').write_text('phase4b-synthetic-fixture-v1\n')
  try:
   replay_bridge.CLOCK_LENGTH=(20,20,20)
   parent=FixtureParent(root,guard);k=Key(1,42,43,'X1','A');tr,up,base=parent.training(k)
   model=model_stage4b.fit_gate(root,k,tr,'a'*64,up,guard)
   E=parent.evaluation(k);forecast=model_stage4b.forecast(root,k,tr,E,parent.calibrate,{'synthetic_upstream':up},guard)
   import numpy as np
   with np.load(root/'forecasts'/k.name/'forecast.npz',allow_pickle=False) as z:pred={n:z[n].copy() for n in ('timestamp','B','weights','p','joint')}
   q,ident,hashes,exact,replay=parent.market(1)
   account=account_stage4b.run(root,k,E,pred,design_sha='a'*64,forecast_commit_sha=model_stage4b.sha(root/'forecasts'/k.name/'COMMIT.json'),grid=q,grid_identity=ident,grid_hashes=hashes,exact_direction=exact,replay_account=replay,guard=guard)
   dk=k.parent_key;baseline=parent.prepare_diagonal(dk)
   if model['status']!='selected' or forecast['status']!='pass' or account['status']!='pass' or not baseline['sha256']:raise ValueError('synthetic smoke failure')
   print({'scope':'synthetic-only','best_epoch':model['best_epoch'],'stop_epoch':model['final_epoch'],'days':account['days'],'account_sha256':account['sha256'],'baseline_sha256':baseline['sha256']},flush=True)
  finally:replay_bridge.CLOCK_LENGTH=previous
if __name__=='__main__':run()
