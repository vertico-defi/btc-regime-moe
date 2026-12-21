import unittest
import numpy as np
from aggregation import aggregate
class Aggregate(unittest.TestCase):
 def test_required_example(self):
  b=np.array([[.1,.5,0,0,0,0]]);d=np.array([[.8,.4,0,0,0,0]]);w=np.array([[.5,.5,0,0,0,0]])
  p,h,q=aggregate(b,d,d,w,[[.5]])
  np.testing.assert_allclose(p,[[.14,.16,.70]]);np.testing.assert_allclose(h,[[.3]]);np.testing.assert_allclose(q,[[.14/.3]])
 def test_zero(self):
  p,h,d=aggregate([[0]],[[.8]],[[.4]],[[1]],[[.5]])
  np.testing.assert_array_equal(p,[[0,0,1]]);self.assertTrue(np.isnan(d[0,0]))
 def test_scalar_batch_and_errors(self):
  p,h,d=aggregate([[.5],[.3]],[[1],[0]],[[0],[1]],[[1],[1]],[[1],[0]])
  np.testing.assert_allclose(p,[[.5,0,.5],[.3,0,.7]])
  with self.assertRaises(ValueError):aggregate([[1,1]],[[1,1]],[[1,1]],[[.5,.4]],[[.5]])
if __name__=='__main__':unittest.main()
