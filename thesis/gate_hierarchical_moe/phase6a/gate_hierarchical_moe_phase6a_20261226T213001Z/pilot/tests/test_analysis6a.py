import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase6a_runner/src'))
import analysis6a as a
class Analysis(unittest.TestCase):
 def test_no_trades_sharpe_undefined(self):
  d=np.zeros((1096,3,5));e=np.zeros((3,3,5,5));e[:,:,:,:3]=1
  v=a.linked(d,e);self.assertTrue(np.isnan(v['sharpe']).all());self.assertTrue((v['gross_return']==0).all())
 def test_annual_axis_reconciliation(self):
  d=np.zeros((1096,3,5));e=np.zeros((3,3,5,5));e[:,:,:,:3]=1;e[2,1,4,2]=1.01
  with self.assertRaises(ValueError):a.linked(d,e)
 def test_wrong_rng_block_rejected(self):
  with self.assertRaises(ValueError):a.indices(np.random.default_rng(1),5)
 def test_full_interval_inventory(self):
  rng=np.random.default_rng(42);d=rng.normal(.0001,.001,size=(1096,3,5));s=rng.uniform(.5,.8,size=(1096,3,5));n=np.ones((1096,3),dtype=np.int64)
  rows=a.inference(d,s,n,lambda:True)
  self.assertEqual(len(rows),42);self.assertTrue(all(x['attempted']==5000 and x['defined']==5000 for x in rows))
