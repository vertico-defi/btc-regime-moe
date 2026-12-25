import unittest
import numpy as np
from sensitivity4a import summarize
class Sensitivity(unittest.TestCase):
 def test_equal_paths_cancel_for_all_years(self):
  rng=np.random.default_rng(42);x=np.repeat(rng.normal(size=(1096,3,1)),22,axis=2);rows=summarize(x)
  self.assertEqual(len(rows),44)
  for row in rows:
   for key in ('linked','seed_42','seed_43','seed_44','year_2023','year_2024','year_2025','omit_2023','omit_2024','omit_2025'):self.assertAlmostEqual(row[key],0.,places=12)
