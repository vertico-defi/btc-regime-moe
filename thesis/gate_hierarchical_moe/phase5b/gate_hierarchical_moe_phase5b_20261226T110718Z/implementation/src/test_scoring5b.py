import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import scoring5b as s

class Scoring(unittest.TestCase):
 def test_thresholds_and_bins(self):
  x=s.binary(np.array([0.,.45,.5,.55,1.]),np.array([0,1,1,1,1]))
  self.assertEqual((x['ties'],x['calls'],x['abstentions']),(1,4,1))
  self.assertEqual((x['tp'],x['fn']),(2,2));self.assertEqual(x['reliability'][-1]['count'],1)
  self.assertEqual(s.breakout(np.array([.199,.2]),np.array([0,1]))['screen_confusion']['tp'],1)
 def test_joint_and_unknown(self):
  r=s.joint(np.array([0.,.5,1.]),np.array([.5,.4,1.]),np.array([2,1,0]))
  self.assertAlmostEqual(r['log_loss'],-np.log(.3)/3)
  with self.assertRaises(ValueError):s.joint(np.array([.5]),np.array([.5]),np.array([-1]))
 def test_undefined_and_validation(self):
  r=s.binary(np.array([]),np.array([]));self.assertIsNone(r['precision']);self.assertIsNone(r['log_loss'])
  with self.assertRaises(ValueError):s.binary(np.array([np.nan]),np.array([1]))

if __name__=='__main__':unittest.main()
