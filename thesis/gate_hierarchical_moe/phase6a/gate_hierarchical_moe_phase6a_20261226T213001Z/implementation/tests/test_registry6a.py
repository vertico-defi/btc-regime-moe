import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase6a_runner/src'))
import registry6a,replay6a
class Registry(unittest.TestCase):
 def test_counts(self):
  self.assertEqual(len(registry6a.KEYS),45);self.assertEqual(sum(k.inherited for k in registry6a.KEYS),0)
 def test_pilot_only_fold_one_seed_42(self):
  self.assertEqual(replay6a._bounds(registry6a.Key(1,42,'P'),7)[1]-replay6a._bounds(registry6a.Key(1,42,'P'),7)[0],7*86400000)
  with self.assertRaises(ValueError):replay6a._bounds(registry6a.Key(3,42,'P'),7)
