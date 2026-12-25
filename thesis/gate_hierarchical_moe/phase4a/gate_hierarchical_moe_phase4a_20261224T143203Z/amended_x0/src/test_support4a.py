import unittest
import numpy as np
from support4a import common_mask,fit_scaler,transform
class Support(unittest.TestCase):
 def test_availability_is_causal(self):
  t=np.arange(80,dtype=np.int64)*60000;e=np.ones(80,bool);p=np.ones(80);b=np.ones(80,bool)
  a=common_mask(t,e,p,b)['common'];p[65]=np.nan;b[66]=False
  c=common_mask(t,e,p,b)['common'];np.testing.assert_array_equal(a[:65],c[:65]);self.assertFalse(c[65]);self.assertFalse(c[66]);self.assertFalse(c[67])
 def test_training_only_and_constants(self):
  x=np.array([[1.,2.],[3.,2.],[10000.,9.]])
  sc=fit_scaler(x,[True,True,False]);np.testing.assert_array_equal(sc['mean'],[2.,2.]);np.testing.assert_array_equal(transform(x,sc)[:2],[[-1.,0.],[1.,0.]])
 def test_bad_clock(self):
  with self.assertRaises(ValueError):common_mask([0,60001],[1,1],[1,1],[1,1])
