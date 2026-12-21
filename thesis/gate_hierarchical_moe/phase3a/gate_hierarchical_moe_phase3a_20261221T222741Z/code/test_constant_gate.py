import unittest
import numpy as np
from constant_gate import fit_constant
class ConstantGateTest(unittest.TestCase):
 def test_identical(self):
  x=np.tile(np.array([[1.],[-1.],[2.]]),(1,4));r=fit_constant(x,[1,0,1]);np.testing.assert_array_equal(r['weights'],np.full(4,.25));self.assertFalse(r['identified'])
 def test_vertex(self):
  x=np.tile(np.array([3.,1.,-1.,-3.]),(20,1));r=fit_constant(x,np.ones(20));self.assertGreater(r['weights'][0],.999999);self.assertLessEqual(r['simplex_gap'],1e-7)
 def test_duplicate_columns(self):
  x=np.array([[2,2,-1,-2],[-2,-2,1,2],[1,1,-1,-2],[-1,-1,1,2]],float);r=fit_constant(x,[1,0,1,0]);self.assertAlmostEqual(r['weights'][0],r['weights'][1],places=12)
if __name__=='__main__':unittest.main()
