import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import diagnostic_stage5b as d
class Diagnostics(unittest.TestCase):
 def test_weighted_loss_neutral(self):
  y=np.array([0.,1.]);F=np.full((2,6),.5);loss=d._weighted_losses(y,F,np.array([.3,.7]));self.assertEqual(len(loss),9);self.assertTrue(np.allclose(loss,np.log(2)))
  self.assertIsNone(d._weighted_losses(y,F,np.zeros(2)))
 def test_unavailable_exit_posteriors_are_not_invented(self):
  account={'trades':np.array([(1,),(3,)],dtype=[('exit','i8')])};clock=np.array([1,2],dtype=np.int64);q=np.array([[1.,0,0,0,0,0],[0.,1,0,0,0,0]]);flags=np.array([1,0,0,0,0,0],bool)
  value=d._exit_coverage(account,clock,q,flags);self.assertEqual(value['rows'],1);self.assertEqual(value['unavailable_exit_posteriors'],1);self.assertEqual(value['selection_mass_share'],1.)
if __name__=='__main__':unittest.main()
