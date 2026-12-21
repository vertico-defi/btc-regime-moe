import unittest
import numpy as np
from training_data import training_rows,fit_scaler,apply_scaler
class TrainingDataTest(unittest.TestCase):
 def sample(self):
  t=np.arange(20,dtype=np.int64)*60000;f={'timestamp':t,'log_v':np.zeros(20),'T':np.ones(20),'Z':np.ones(20),'J':np.ones(20),'R':np.zeros(20),'I':np.zeros(20,bool),'D':np.ones(20,bool)};indices=np.array([0,2,4,6,8,10,12,14,16,18]);l={'timestamp':t[indices],'label_observed':np.ones(10,bool),'outcome':np.array([1,2,0,1,2,9,9,9,9,9])};return f,l
 def test_keyed_purge_before_labels(self):
  f,l=self.sample();r=training_rows(f,l,0,1200000,[0,0,0],[1,1,1]);np.testing.assert_array_equal(r['timestamp'],[0,120000,360000,480000]);np.testing.assert_array_equal(r['target'],[1,0,1,0]);self.assertEqual(r['X'].shape,(4,9))
 def test_duplicate_clock_rejected(self):
  f,l=self.sample();l['timestamp'][1]=l['timestamp'][0]
  with self.assertRaises(ValueError):training_rows(f,l,0,1200000,[0,0,0],[1,1,1])
 def test_scaler_uses_fit_only_and_zeroes_constant(self):
  x=np.arange(90,dtype=float).reshape(10,9);x[:,2]=7;sc=fit_scaler(x[:7]);a=apply_scaler(x[7:],sc);x[7:]+=1e6;b=apply_scaler(x[7:],sc);self.assertEqual(sc['mean'][2],7.);self.assertTrue(sc['constant'][2]);self.assertTrue(np.all(a[:,2]==0));self.assertTrue(np.all(b[:,2]==0))
 def test_missing_join_rejected(self):
  f,l=self.sample();l['timestamp'][1]+=1
  with self.assertRaises(ValueError):training_rows(f,l,0,1200000,[0,0,0],[1,1,1])
if __name__=='__main__':unittest.main()
