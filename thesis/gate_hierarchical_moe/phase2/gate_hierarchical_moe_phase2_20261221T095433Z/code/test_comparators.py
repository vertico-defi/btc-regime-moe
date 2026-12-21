import unittest
import numpy as np
from comparators import fit_constant,fit_direct,direct_predict
class ComparatorTest(unittest.TestCase):
 def test_flat(self):
  q=fit_constant([.5,.7],[.5,.7],[1,0]);self.assertEqual(q['weight'],.5);self.assertFalse(q['identified'])
 def test_endpoint(self):
  self.assertEqual(fit_constant([.9,.1],[.5,.5],[1,0])['weight'],1.)
 def test_direct_and_constant_column(self):
  rng=np.random.default_rng(42);x=rng.normal(size=(200,9));x[:,2]=7;y=(x[:,0]+rng.normal(size=200)>.0).astype(float);r=fit_direct(x,y);self.assertTrue(r['constant'][2]);self.assertLess(r['gradient_check_error'],1e-7);p=direct_predict(x,r);self.assertEqual(p.shape,(200,));self.assertTrue(np.all((p>=0)&(p<=1)))
 def test_reject_one_class(self):
  with self.assertRaises(ValueError):fit_direct(np.zeros((10,9)),np.ones(10))
if __name__=='__main__':unittest.main()
