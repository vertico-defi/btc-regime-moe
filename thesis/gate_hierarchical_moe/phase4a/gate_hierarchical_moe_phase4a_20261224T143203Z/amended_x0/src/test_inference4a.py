import unittest
import numpy as np
from inference4a import KEYS,sharpe,_contrast,all_contrasts,infer
class Inference(unittest.TestCase):
 def test_sharpe_undefined(self):
  self.assertTrue(np.isnan(sharpe(np.ones((10,2)),axis=0)).all());self.assertTrue(np.isnan(sharpe(np.full((10,2),.1),axis=0)).all())
 def test_identical_policies_zero_contrast(self):
  values=np.tile(np.arange(1.,23.),(3,1));terms=all_contrasts()[('p20','D_X2_minus_X1')]
  manual=np.mean(values[:,KEYS.index(('X2','N','p20'))]-values[:,KEYS.index(('X2','A','p20'))]-values[:,KEYS.index(('X1','N','p20'))]+values[:,KEYS.index(('X1','A','p20'))])
  self.assertEqual(_contrast(values,terms),manual)
 def test_undefined_nonzero_term_propagates(self):
  values=np.ones((3,22));terms=all_contrasts()[('p20','D_X2_minus_X1')];key=next(iter(terms));values[1,KEYS.index(key)]=np.nan
  self.assertTrue(np.isnan(_contrast(values,terms)))

 def test_common_path_bootstrap(self):
  rng=np.random.default_rng(77);base=rng.normal(size=(1096,3,1));daily=np.repeat(base,22,axis=2)
  records=infer(daily,draws=100,batch=100)
  self.assertEqual(len(records),132)
  for r in records:
   self.assertEqual(r['valid'],100);self.assertEqual(r['undefined'],0)
   self.assertAlmostEqual(r['estimate'],0.,places=12);self.assertAlmostEqual(r['lower'],0.,places=12);self.assertAlmostEqual(r['upper'],0.,places=12)
