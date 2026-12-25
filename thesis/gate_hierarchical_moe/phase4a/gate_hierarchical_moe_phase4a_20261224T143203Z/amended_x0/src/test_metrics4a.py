import unittest
import numpy as np
from metrics4a import economics
class Metrics(unittest.TestCase):
 def test_linked_peaks_and_turnover(self):
  a=np.array([[.2,-.1]]);b=np.array([[-.1,.2]])
  out=economics([a,b],[np.array([[1.,1.2,1.08,.1,2.]]),np.array([[.9,1.08,1.08,.1,2.]])])
  self.assertAlmostEqual(out['gross_return'][0],1.08*1.08-1)
  self.assertAlmostEqual(out['max_drawdown'][0],1-(1.08*.9)/1.2)
  self.assertEqual(out['turnover'][0],4.)
 def test_reject_inconsistent_terminal(self):
  with self.assertRaises(ValueError):economics([np.array([[.1,.1]])],[np.array([[1.,1.21,1.3,0.,2.]])])
