import unittest,numpy as np
from models import gain,joint,losses,separable_two
class Checks(unittest.TestCase):
 def test_zero_boundary(self):self.assertEqual(gain([1,1,1,1],[0,0,1,0])['gain'],0)
 def test_positive_opt(self):self.assertGreater(gain([1,1,-1,-1],[1,1,0,1])['gain'],0)
 def test_missing(self):self.assertIsNone(gain([1],[1])['gain'])
 def test_separation(self):self.assertEqual(gain([1,-1],[1,0])['status'],'separation')
 def test_manual(self):self.assertAlmostEqual(losses([.8],[1])[0],-np.log(.8))
 def test_two_separation(self):self.assertTrue(separable_two(np.array([1.,-1]),np.array([0.,0.]),np.array([1,0])))
 def test_joint_boundary(self):
  x=np.array([1.,1.,-1.,-1.]);y=np.array([1,1,0,1]);z=-x;h=gain(x,y)['gain'];r=joint(x,z,y,h);self.assertGreaterEqual(r['g'],0);self.assertGreaterEqual(r['h'],0)
if __name__=='__main__':unittest.main()
