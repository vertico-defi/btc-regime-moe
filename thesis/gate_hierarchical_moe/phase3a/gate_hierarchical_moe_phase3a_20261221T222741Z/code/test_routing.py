import unittest
import numpy as np,torch
from mixture import gate
from routing import streams,weights,ARMS
class RoutingTest(unittest.TestCase):
 def test_shared_bank_and_uniform(self):
  p=np.array([[.8,.6,.4,.2],[.5,.5,.5,.5]]);w=np.full((2,4),.25);out,g,t=streams(p,[.2,.3],[.4,.5],w,w,np.full(4,.25));self.assertEqual(set(out),set(ARMS));np.testing.assert_allclose(out['A'],out['F']);np.testing.assert_allclose(out['N'],out['K']);np.testing.assert_array_equal(g,[2,0]);np.testing.assert_array_equal(t,[0,4])
 def test_context_weight_shape(self):
  a=weights(gate(1,42,'A'),np.zeros((1,5)));np.testing.assert_allclose(a,np.full((1,4),.25))
 def test_shape_errors(self):
  with self.assertRaises(ValueError):streams([[.1,.2]], [.5],[.5],[[.5,.5]],[[.5,.5]],[.25]*4)
if __name__=='__main__':unittest.main()
