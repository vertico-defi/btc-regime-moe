"""Synthetic timing-boundary checks; no service or account access."""
import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from retirement_window import assess
class Tests(unittest.TestCase):
 def setUp(self):self.a={'status':'aggregate_checkpoint_check_only','flat_no_pending':True,'checkpoint_ms':6000,'observed_at_ms':6100}
 def test_valid_and_races(self):
  self.assertTrue(assess(self.a,6100)['safe_window']);self.assertFalse(assess(dict(self.a,checkpoint_ms=58900,observed_at_ms=59000),59000)['safe_window']);self.assertFalse(assess(dict(self.a,checkpoint_ms=400,observed_at_ms=500),500)['safe_window'])
  for field,value in [('flat_no_pending',False),('checkpoint_ms',4999),('status','other')]:
   a=copy.deepcopy(self.a);a[field]=value;self.assertFalse(assess(a,6100)['safe_window'])
 def test_bad_inputs(self):
  with self.assertRaises(ValueError):assess(dict(self.a,checkpoint_ms=6200),6100)
  with self.assertRaises(ValueError):assess(self.a,6100,stop_timeout_ms=0)
if __name__=='__main__':unittest.main()
