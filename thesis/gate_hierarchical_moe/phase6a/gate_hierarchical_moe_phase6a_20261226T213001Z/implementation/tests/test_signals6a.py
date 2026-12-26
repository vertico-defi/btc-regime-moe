import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase6a_runner/src'))
import signals6a
class Signals(unittest.TestCase):
 def test_no_activity_scales(self):
  scale,n=signals6a.scales(np.zeros((10,6)),np.ones(10,bool));self.assertTrue(np.all(scale==1));self.assertTrue(np.all(n==0))
 def test_imbalance_and_recovery(self):
  x=np.zeros((2,9));u=np.zeros((2,8));l=np.zeros((2,8));l[:,0]=[.3,-.3];l[:,5]=[-.2,.2];l[:,6]=1;l[:,7]=0
  out=signals6a.signals(x,u,l);self.assertEqual(out[:,4].tolist(),[.3,-.3]);self.assertEqual(out[:,5].tolist(),[-.2,.2])
