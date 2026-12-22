import unittest
import numpy as np
from phase3b_paired import ARMS,contrasts,bootstrap
class PairedTest(unittest.TestCase):
 def test_four_term_interaction_and_ignored_missing_zero_terms(self):
  x=np.arange(27,dtype=float).reshape(3,9)/10;x[0,ARMS.index('U')]=np.nan;v=contrasts(x)
  np.testing.assert_allclose(v[:,2],v[:,0]-v[:,1],rtol=0,atol=2e-14)
  np.testing.assert_allclose(v[:,2],v[:,3]-v[:,4],rtol=0,atol=2e-14)
  self.assertTrue(np.isfinite(v[0,0]));self.assertTrue(np.isnan(v[0,11]))
 def test_paired_bootstrap_shared_samples_and_identical_arms(self):
  rng=np.random.default_rng(42);r=rng.normal(0,.01,(42,3,9));r[:,:,ARMS.index('Aj')]=r[:,:,ARMS.index('Nj')];out=bootstrap(r,[14,14,14],3,batches=1);self.assertEqual(out.shape,(100,13));np.testing.assert_array_equal(out[:,0],np.zeros(100))
if __name__=='__main__':unittest.main()
