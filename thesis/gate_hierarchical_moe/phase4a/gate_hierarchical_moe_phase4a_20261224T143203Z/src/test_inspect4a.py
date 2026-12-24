import unittest
from inspect4a import parse
class Inspector(unittest.TestCase):
 def test_valid_and_disagreement(self):
  o=parse(['--year','2024','--seed','42','--condition','X2','--arm','N','--screen','p20','--compare','X1','--event','disagreement','--last','3'])
  self.assertEqual((o.year,o.compare,o.last),(2024,'X1',3))
 def test_no_reserved_or_naive_time(self):
  with self.assertRaises(SystemExit):parse(['--year','2026','--seed','42','--condition','X0','--arm','F','--screen','native'])
  with self.assertRaises(ValueError):parse(['--year','2024','--seed','42','--condition','X0','--arm','F','--screen','native','--at','2024-01-01T00:00:00'])
