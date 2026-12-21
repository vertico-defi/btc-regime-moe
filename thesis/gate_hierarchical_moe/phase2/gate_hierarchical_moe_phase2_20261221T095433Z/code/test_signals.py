import unittest
import numpy as np
from signals import endpoint_features,fit_nonnegative_gain,probabilities,joint
class SignalTest(unittest.TestCase):
 def test_constant(self):
  a=endpoint_features(np.ones((1,31)));self.assertEqual(a['R'][0],0);self.assertEqual(a['T'][0],0);self.assertFalse(a['D'][0]);self.assertEqual(a['v'][0],1e-8)
 def test_sign_symmetry(self):
  x=np.cumsum(np.random.default_rng(42).normal(size=(100,31)),axis=1);a=endpoint_features(x);b=endpoint_features(-x)
  for k in ('T','Z','Zprev','J','R'):np.testing.assert_allclose(a[k],-b[k],atol=1e-12)
  np.testing.assert_array_equal(a['I'],b['I']);np.testing.assert_array_equal(a['D'],b['D'])
 def test_activation_rules(self):
  x=np.zeros((4,31));x[:,-2]=[2,2,2,-2];x[:,-1]=[1.5,2.5,-.1,-1.5];r=endpoint_features(x);np.testing.assert_array_equal(r['I'],[True,False,False,True]);self.assertLess(r['R'][0],0);self.assertGreater(r['R'][3],0)
 def test_gain_boundary(self):
  g=fit_nonnegative_gain(np.array([1.,-1.]),np.array([0.,1.]));self.assertEqual(g['gain'],0.);self.assertTrue(g['boundary'])
 def test_gain_interior(self):
  g=fit_nonnegative_gain(np.array([1.,1.,-1.,-1.]),np.array([1.,0.,0.,0.]));self.assertGreater(g['gain'],0.);self.assertLess(abs(g['derivative_at_gain']),1e-9);self.assertEqual(probabilities([0],g['gain'])[0],.5)
 def test_joint_zero(self):
  q=joint(np.array([0.,.5]),np.array([.8,.7]));np.testing.assert_allclose(q.sum(axis=1),1);np.testing.assert_array_equal(q[0],[0,0,1])
 def test_future_prefix(self):
  x=np.arange(100,dtype=float);a=endpoint_features(np.stack((x[:31],x[1:32])));x[32:]=-9e9;b=endpoint_features(np.stack((x[:31],x[1:32])))
  for k in a:np.testing.assert_array_equal(a[k],b[k])
if __name__=='__main__':unittest.main()
