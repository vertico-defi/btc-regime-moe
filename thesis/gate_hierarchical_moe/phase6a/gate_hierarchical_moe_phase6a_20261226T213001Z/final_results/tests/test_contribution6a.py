import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase6a_runner/src'))
import contribution6a as c
class Contribution(unittest.TestCase):
 def test_exact_thresholds_and_ablation(self):
  self.assertEqual(c.calls(np.array([.2,.2,np.nextafter(.2,0)]),np.array([.55,.45,1.])).tolist(),[1,-1,0])
  h=np.full((2,6),.5);h[:,0]=[.9,.1];a=c.ablate(h,1,np.full(2,.2),np.array([True,False]),np.array([True,True]),np.array([1.,0.]))
  self.assertEqual(a[0]['entries_enabled'],2);self.assertEqual(a[0]['changed_when_original_available'],1);self.assertEqual(a[1]['entries_enabled'],0)
 def test_alpha_zero_neutralizes_every_head(self):
  h=np.full((3,6),.9);a=c.ablate(h,0,np.ones(3),np.ones(3,bool),np.ones(3,bool),np.ones(3));self.assertTrue(all(x['unchanged']==3 for x in a))
