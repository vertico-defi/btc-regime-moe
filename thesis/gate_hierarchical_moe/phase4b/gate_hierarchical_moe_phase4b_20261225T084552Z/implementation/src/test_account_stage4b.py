import sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import numpy as np
import replay_bridge as rb
from cross_keys import Key
from account_stage4b import run
class AccountStage(unittest.TestCase):
 def test_actual_replay_and_commit_recovery(self):
  p=Path(__file__).resolve().parents[2].parent/'gate_hierarchical_moe_phase4a_20261224T143203Z/phase4a_runner/src';sys.path.insert(0,str(p))
  try:
   import replay4a
   lo=1672531200000;end=lo+7*rb.DAY;t=lo+np.arange(12,dtype=np.int64)*60000
   e=SimpleNamespace(t=t,b=np.zeros(len(t)),P=np.full((len(t),4),.5));pred={'timestamp':t,'B':e.b,'p':np.full(len(t),.5),'weights':np.full((len(t),4),.25)}
   grid=np.broadcast_to(np.float64(100.),((end-lo)//100,));k=Key(1,42,43,'X1','A');hashes={f'2023-{i:02}':'a'*64 for i in range(1,13)}
   def bounds(key,days):return lo,end,end
   with tempfile.TemporaryDirectory() as d,patch.object(rb,'CLOCK_LENGTH',(12,12,12)),patch.object(rb,'_bounds',bounds):
    root=Path(d).resolve();kw=dict(design_sha='1'*64,forecast_commit_sha='2'*64,grid=grid,grid_identity=(1,2),grid_hashes=hashes,exact_direction=lambda *a:0,replay_account=replay4a.account,guard=lambda:True)
    m=run(root,k,e,pred,**kw);self.assertEqual(m['days'],7);self.assertEqual(run(root,k,e,pred,**kw),m)
    (root/'accounts'/k.name/'account.npz').write_bytes(b'changed')
    with self.assertRaises(ValueError):run(root,k,e,pred,**kw)
  finally:sys.path.remove(str(p))
if __name__=='__main__':unittest.main()
