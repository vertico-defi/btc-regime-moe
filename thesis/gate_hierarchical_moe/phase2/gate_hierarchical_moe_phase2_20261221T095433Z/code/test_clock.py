import unittest
import numpy as np
from clock import make_parts,supervised_mask,utc_ms,STOP
class ClockTest(unittest.TestCase):
 def test_elapsed_split(self):
  a=utc_ms('2022-01-01T00:00:00Z');b=utc_ms('2022-08-01T00:00:00Z');s={'A':['2022-01-01T00:00:00Z','2022-08-01T00:00:00Z'],'B':['2022-08-01T00:00:00Z','2022-11-01T00:00:00Z'],'C':['2022-11-01T00:00:00Z','2023-01-01T00:00:00Z'],'E':['2023-01-01T00:00:00Z','2024-01-01T00:00:00Z']};self.assertEqual(make_parts(s)['A_fit'],(a,a+(b-a)*85//100))
 def test_strict_guard(self):
  hi=STOP;t=np.array([hi-600201,hi-600200,hi-600199],dtype=np.int64);np.testing.assert_array_equal(supervised_mask(t,hi-1000000,hi),[True,False,False])
 def test_no_reserved(self):
  with self.assertRaises(ValueError):supervised_mask(np.array([STOP],dtype=np.int64),STOP,STOP+60000)
if __name__=='__main__':unittest.main()
