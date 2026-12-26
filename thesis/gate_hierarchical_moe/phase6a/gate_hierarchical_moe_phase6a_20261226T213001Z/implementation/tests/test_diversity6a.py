import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase6a_runner/src'))
import diversity6a
class Diversity(unittest.TestCase):
 def test_constant_correlation_is_undefined(self):
  self.assertIsNone(diversity6a.correlate([1,1],[1,2])['value'])
 def test_pair_inventory_and_opposition(self):
  t=np.array([0,60000],dtype=np.int64);s=np.ones((2,6));h=np.full((2,6),.5);h[:,0]=.6;h[:,1]=.4
  rows=diversity6a.summary(t,s,h,np.array([True,True]),np.array([1.,0.]));self.assertEqual(len(rows),15);self.assertEqual(rows[0]['opposing_directions'],2)
