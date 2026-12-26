import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase6a_runner/src'))
import chronology6a as c
class Chronology(unittest.TestCase):
 def test_purge_both_boundaries(self):
  p=c.partition(1);lo,hi=p['B_fit'];t=np.array([lo-1,lo,hi-c.HORIZON-1,hi-c.HORIZON,hi-1],dtype=np.int64)
  self.assertEqual(c.mask(t,lo,hi).tolist(),[False,True,True,False,False])
 def test_reserved_and_duplicate_rejected(self):
  lo,hi=c.partition(3)['E']
  with self.assertRaises(ValueError):c.mask(np.array([lo,c.CUTOFF]),lo,hi)
  with self.assertRaises(ValueError):c.mask(np.array([lo,lo]),lo,hi)
 def test_joint_training_uses_two_purged_slices(self):
  p=c.partition(2);a,b=p['A_validation'],p['B_fit'];t=np.array([a[0],a[1]-c.HORIZON,b[0],b[1]-c.HORIZON],dtype=np.int64);m=c.cohorts(t,2)
  self.assertEqual(m['W'].tolist(),[True,False,True,False])
