import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase5c_runner/src'))
import numerics5c as n

class FrozenIntervention(unittest.TestCase):
 def test_original_order_and_exact_neutral(self):
  f=np.array([[.6,.5,.5,.5,.7,.5],[.5]*6],dtype=np.float64);w=np.array([.8,0,0,0,.2,0],dtype=np.float64);b=np.array([.2,0.],dtype=np.float64);original=np.sum(f*w,axis=1);original[np.all(f==.5,axis=1)]=.5
  out,joint=n.probabilities(f,w,b,original);self.assertEqual(out[1,1],.5);self.assertAlmostEqual(out[0,2]-out[0,1],.04);np.testing.assert_allclose(joint.sum(axis=-1),1)
  with self.assertRaises(ValueError):n.probabilities(f,w,b,original+1e-8)
 def test_inclusive_thresholds_and_end_guard(self):
  t=np.array([0,60000,120000],dtype=np.int64);b=np.array([.2,.2,.2]);p=np.array([.55,.45,.55]);np.testing.assert_array_equal(n.calls(t,b,p,720200),[1,-1,0])
 def test_bootstrap_year_boundaries_and_rng(self):
  a=n.bootstrap_indices(np.random.default_rng(20261219),7);b=n.bootstrap_indices(np.random.default_rng(20261219),7);self.assertTrue(np.array_equal(a,b));self.assertEqual(a.shape,(100,1096));self.assertTrue(((a[:,:365]>=0)&(a[:,:365]<365)).all());self.assertTrue(((a[:,731:]>=731)&(a[:,731:]<1096)).all())
 def test_wrong_column_and_clock_rejected(self):
  with self.assertRaises(ValueError):n.calls(np.array([1,1],dtype=np.int64),np.array([.2,.2]),np.array([.5,.5]),1000000)
  with self.assertRaises(ValueError):n.probabilities(np.zeros((2,5)),np.array([1.,0,0,0,0,0]),np.ones(2),np.ones(2))
if __name__=='__main__':unittest.main()
