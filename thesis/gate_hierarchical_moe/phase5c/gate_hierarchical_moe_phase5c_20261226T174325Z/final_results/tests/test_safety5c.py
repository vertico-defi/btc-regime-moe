import json,sys,tempfile,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase5c_runner/src'))
import analysis5c,numerics5c,replay5c,store5c
from registry5c import Key
class Safety(unittest.TestCase):
 def test_2025_pilot_and_prior_year_rejection(self):
  lo,end,guard=replay5c._bounds(Key(3,42,'K6N'),7);self.assertEqual(end-lo,7*86400000);self.assertEqual(guard,numerics5c.STOP)
  with self.assertRaises(ValueError):replay5c._bounds(Key(1,42,'K6N'),7)
 def test_flat_and_constant_sharpe_undefined(self):
  self.assertIsNone(analysis5c.sharpe(np.zeros(365)));self.assertIsNone(analysis5c.sharpe(np.full(365,.1)))
  self.assertTrue(np.isnan(numerics5c._sharpe(np.zeros((1,365,3,3)))).all())
 def test_atomic_commit_detects_corruption(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'unit';a={'x':np.arange(4,dtype=np.float64)};b={'scope':'synthetic'};store5c.commit_arrays(p,'fixture','one',b,a,compress=True)
   self.assertTrue(np.array_equal(store5c.verify_arrays(p,'fixture','one',b)['x'],a['x']))
   with open(p/'arrays.npz','ab') as f:f.write(b'corrupt')
   with self.assertRaises(ValueError):store5c.verify_arrays(p,'fixture','one',b)
 def test_seed_policy_axis_regression(self):
  d=np.zeros((366,3,3));d[:,0,0]=.0001;d[:,1,0]=.0002;d[:,2,0]=.0003;v=np.prod(1+d[:,:,0],axis=0)-1;self.assertEqual(v.shape,(3,));self.assertNotEqual(v[0],v[1])
 def test_full_paired_bootstrap_inventory(self):
  rng=np.random.default_rng(42);d=rng.normal(0,.001,(1096,3,3));counts=np.ones((1096,3),dtype=np.int64);loss=rng.random((1096,3,3));r=numerics5c.inference(d,loss,counts)
  self.assertEqual(len(r),36);self.assertTrue(all(x['attempted']==5000 and x['defined']==5000 for x in r));self.assertEqual({x['block_days'] for x in r},{3,7,14})
if __name__=='__main__':unittest.main()
