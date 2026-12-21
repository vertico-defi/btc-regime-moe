import unittest
import numpy as np
from paired_phase2 import ARMS,SEEDS,CONTRASTS,sharpe,contrasts,bootstrap
class PairedTest(unittest.TestCase):
 def test_no_variance_undefined(self):self.assertTrue(np.isnan(sharpe(np.zeros((30,3,9)))).all())
 def test_contrasts(self):
  x=np.tile(np.arange(9,dtype=float),(3,1));c=contrasts(x);self.assertEqual(c.shape,(3,len(CONTRASTS)));self.assertTrue(np.all(c[:,0]==1));np.testing.assert_allclose(c[:,4],c[:,0]-c[:,3])
 def test_joint_deterministic_bootstrap(self):
  r=np.random.default_rng(8).normal(size=(30,3,9))*.001;x=bootstrap(r,[10,10,10],3,batches=1);y=bootstrap(r,[10,10,10],3,batches=1);np.testing.assert_array_equal(x,y);self.assertEqual(x.shape,(100,len(CONTRASTS)))
 def test_no_seed_dropped(self):
  r=np.ones((20,3,9));r[:,0,:]=np.arange(20)[:,None];z=contrasts(sharpe(r));self.assertTrue(np.isnan(z.mean(axis=0)).all())
if __name__=='__main__':unittest.main()
