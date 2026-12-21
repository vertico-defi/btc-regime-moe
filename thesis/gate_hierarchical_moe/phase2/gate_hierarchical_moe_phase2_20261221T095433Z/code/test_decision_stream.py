import unittest
import numpy as np
from decision_stream import ARMS,group_ids,pool,verify_joint
class StreamTest(unittest.TestCase):
 def test_all_arms_and_neutral(self):
  t=np.array([.2,.7,.5]);m=np.array([.8,.4,.5]);u=np.array([.3,.4,.5]);a=np.array([0.,.5,1.]);
  for name in ARMS:
   p=pool(name,t,m,u,a);self.assertEqual(p.shape,t.shape);self.assertTrue(np.all((0<=p)&(p<=1)))
  np.testing.assert_array_equal(pool('A0',t,m,u,a),a*t+(1-a)*.5)
 def test_groups(self):
  h=np.zeros((4,5));h[1:,3]=1;p=np.array([.2,.2,.7,.5]);q=np.array([.8,.8,.7,.5]);np.testing.assert_array_equal(group_ids(h,p,q),[0,1,2,3])
 def test_no_mass_abstention(self):
  q=verify_joint(np.array([0.,.5]),np.array([.9,.2]));np.testing.assert_array_equal(q[0],[0.,0.,1.])
 def test_bad_weight(self):
  with self.assertRaises(ValueError):pool('N',[.2],[.4],[.5],[1.1])
if __name__=='__main__':unittest.main()
