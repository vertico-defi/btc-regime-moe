import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import analysis_stage5b as a
class Analysis(unittest.TestCase):
 def test_null_sharpes_and_seedwise_loss(self):
  panel=np.zeros((4,3,15));sums=np.ones((4,3));counts=np.ones((4,3))*2
  r=a._sensitivity(panel,sums,counts,np.arange(4),np.array([0,2]))
  self.assertIsNone(r['SH01']);self.assertEqual(r['LL01'],.5)
  counts[:,2]=0;r=a._sensitivity(panel,sums,counts,np.arange(4),np.array([0,2]));self.assertIsNone(r['LL01'])
if __name__=='__main__':unittest.main()
