import unittest
import numpy as np
from features4a import price_features, book_features
class Features(unittest.TestCase):
 def test_flat(self):
  np.testing.assert_array_equal(price_features(np.ones(31)),np.zeros(8))
 def test_book_identity_and_mirror(self):
  a=book_features((99,3,101,1),(99,2,101,2))
  b=book_features((99,1,101,3),(99,2,101,2))
  self.assertAlmostEqual(a[4],0.5*a[3]*a[0],places=10)
  self.assertAlmostEqual(a[0],-b[0]); self.assertAlmostEqual(a[4],-b[4])
 def test_reject_bad(self):
  with self.assertRaises(ValueError): book_features((101,1,99,1),(99,1,101,1))
  with self.assertRaises(ValueError): price_features([1]*30)
if __name__=='__main__': unittest.main()
