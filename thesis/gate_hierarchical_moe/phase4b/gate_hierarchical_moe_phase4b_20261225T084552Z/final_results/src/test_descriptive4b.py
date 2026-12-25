import unittest
import numpy as np
import descriptive4b
class Descriptive(unittest.TestCase):
 def test_no_seed_resampling_or_undefined_replacement(self):
  rng=np.random.default_rng(2027)
  x=rng.normal(0,.001,size=(1096,3,3,2,2))
  d=descriptive4b.describe(x);t=d['matrices']['T']
  np.testing.assert_array_equal(d['row_means'],t.mean(axis=1))
  np.testing.assert_array_equal(d['column_means'],t.mean(axis=0))
  self.assertEqual(sum(d['off_diagonal'][k] for k in ('positive','zero','negative','undefined')),6)
  self.assertEqual(d['omit_upstream']['42']['count'],6)
  self.assertEqual(set(d['year']),{'2023','2024','2025'})
  x[:,0,1,1,1]=0
  d=descriptive4b.describe(x)
  self.assertTrue(np.isnan(d['matrices']['T'][0,1]))
  self.assertTrue(np.isnan(d['off_diagonal']['mean']))
  self.assertGreaterEqual(d['off_diagonal']['undefined'],1)
 def test_rejects_bad_panel(self):
  with self.assertRaises(ValueError):descriptive4b.describe(np.zeros((1,3,3,2,2)))
