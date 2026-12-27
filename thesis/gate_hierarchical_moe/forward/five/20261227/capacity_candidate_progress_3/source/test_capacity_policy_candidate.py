"""Synthetic checks; no changes to the existing guard or live services."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capacity_policy_candidate import calculate,GIB
class Tests(unittest.TestCase):
 def test_reserve_and_componentwise_maximum(self):
  a={'legacy_24h_allowance_bytes':2*GIB,'unexplained_24h_allowance_bytes':3*GIB};b={'legacy_24h_allowance_bytes':GIB,'unexplained_24h_allowance_bytes':4*GIB};d=calculate(17*GIB,a,b,GIB)
  self.assertEqual(d['reserve_bytes'],23*GIB);self.assertEqual(d['legacy_bytes'],2*GIB);self.assertEqual(d['unexplained_bytes'],4*GIB);self.assertEqual(d['temporary_wal_drain_bytes'],2*GIB);self.assertEqual(d['required_bytes'],32*GIB)
 def test_floor_and_double_counting(self):
  a={'legacy_24h_allowance_bytes':0,'unexplained_24h_allowance_bytes':0};d=calculate(14*GIB,a,a,0)
  self.assertEqual(d['required_bytes'],22*GIB+512*1024**2)
 def test_invalid_fails(self):
  a={'legacy_24h_allowance_bytes':0,'unexplained_24h_allowance_bytes':0}
  with self.assertRaises(ValueError):calculate(-1,a,a,0)
  with self.assertRaises(ValueError):calculate(0,{},a,0)
if __name__=='__main__':unittest.main()
