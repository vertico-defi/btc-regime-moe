import unittest
import numpy as np
from phase3a_evaluate import _context_rows
class TestContext(unittest.TestCase):
 def test_equal_weight_ties_and_support(self):
  p=np.array([[.2,.3,.4,.5],[.6,.7,.8,.9]])
  h=np.zeros((2,5));w=np.full((2,4),.25)
  r=_context_rows({},'B_validation',h,p,{'K':w,'A':w,'N':w},np.array([0.,1.]),np.array([.3,.7]),np.array([[-1.,1.]]*3),np.ones(2,bool),np.ones(2,bool),np.array([2,1]))
  q=next(x for x in r if x['context']=='I' and x['level']==0)
  self.assertEqual(q['origins'],2);self.assertEqual(q['hit_support'],2);self.assertEqual(q['N_top_weight_ties'],2);self.assertEqual(q['N_mean_weight_E1'],.25);self.assertEqual(q['period'],'B_validation')
 def test_shape_rejected(self):
  with self.assertRaises(ValueError):_context_rows({},'E',np.ones((2,4)),np.ones((2,4)),{},np.ones(2),np.ones(2),np.ones((3,2)),np.ones(2),np.ones(2),np.ones(2))
