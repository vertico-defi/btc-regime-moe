import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from regime import Filter,predict
class Regime(unittest.TestCase):
 def test_neutrality_and_constant_gains(self):
  fit={'global':[0]*6,'hard':np.zeros((6,6)).tolist(),'soft':np.zeros((6,6)).tolist(),'pooled':np.zeros((6,6)).tolist(),'alpha':{'alpha':1}}
  p,h=predict(np.arange(6),np.ones(6),np.ones(6)/6,fit);np.testing.assert_array_equal(p,np.full(5,.5));np.testing.assert_array_equal(h,np.full((4,6),.5))
 def test_gap_resets_and_duplicate_rejected(self):
  f=Filter(np.ones(6)/6,np.eye(6),np.zeros((6,2)),np.ones((6,2)),np.zeros(2),np.ones(2));a,r=f.update(60000,[0,0]);self.assertTrue(r);b,r=f.update(120000,[0,0]);self.assertFalse(r);c,r=f.update(240000,[0,0]);self.assertTrue(r);np.testing.assert_array_equal(a,c)
  with self.assertRaises(ValueError):f.update(240000,[0,0])
if __name__=='__main__':unittest.main()
