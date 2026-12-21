import unittest
import numpy as np
from label_scan import first_hit
class LabelScanTest(unittest.TestCase):
 def test_no_hit(self):self.assertEqual(first_hit(np.ones(6002)),0)
 def test_up(self):
  p=np.ones(6002);p[55]=1.01;self.assertEqual(first_hit(p),1)
 def test_down_at_deadline(self):
  p=np.ones(6002);p[-1]=.99;self.assertEqual(first_hit(p),2)
 def test_gap_censored(self):
  p=np.ones(6002);p[7]=np.nan;p[20]=1.01;self.assertIsNone(first_hit(p))
 def test_barrier_needs_decimal(self):
  p=np.ones(6002);p[4]=1.005
  with self.assertRaises(ArithmeticError):first_hit(p)
if __name__=='__main__':unittest.main()
