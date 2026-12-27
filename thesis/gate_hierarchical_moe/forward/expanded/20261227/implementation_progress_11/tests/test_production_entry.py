import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import production_entry

class ProductionEntryTest(unittest.TestCase):
 def test_no_plan_when_pilot_is_unverified(self):
  with patch.object(production_entry,'check',side_effect=ValueError('pilot incomplete')):
   with self.assertRaisesRegex(ValueError,'pilot incomplete'):production_entry.prepare('/unverified-pilot')
 def test_rejects_foreign_or_nested_runtime(self):
  with self.assertRaises(ValueError):production_entry.safe_folder('/tmp/foreign')
  with self.assertRaises(ValueError):production_entry.safe_folder(production_entry.ROOT/'runtime/a/b')
