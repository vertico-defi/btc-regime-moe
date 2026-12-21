import unittest,numpy as np
from features import feature_chunk,context
class TestFeatures(unittest.TestCase):
 def test_zero_and_causality(self):
  m=np.full(20000,100.);a=feature_chunk(m,np.array([18000]),np.array([True]));self.assertEqual(a[0,1],0);self.assertEqual(a[0,2],0)
  m[18001:]=1000;b=feature_chunk(m,np.array([18000]),np.array([True]));np.testing.assert_array_equal(a,b)
 def test_context(self):
  c=context(np.array([[1.,-2.,-3.]]),np.zeros(3),np.ones(3));np.testing.assert_allclose(c,[[1,2,3]])
 def test_invalid_eligible(self):
  m=np.full(20000,100.);m[0]=np.nan
  with self.assertRaises(ValueError):feature_chunk(m,np.array([18000]),np.array([True]))
if __name__=='__main__':unittest.main()
