import unittest
from registry4a import *
class Registry(unittest.TestCase):
 def test_counts_aliases(self):
  self.assertEqual(len(CELLS),9);self.assertEqual(BANK['X1'],BANK['X2'])
  self.assertEqual(len({canonical(c,a,s) for c in CONDITIONS for a in ARMS for s in SCREENS}),22)
  self.assertEqual(sum(len(contrasts(s)) for s in SCREENS),44)
 def test_primary_signs(self):
  c=contrasts('p20')['D_X2_minus_X1']
  self.assertEqual(c,{('X2','N','p20'):1,('X2','A','p20'):-1,('X1','N','p20'):-1,('X1','A','p20'):1})
