"""Fail-closed tests for the five-account public-pilot entry point."""
import sys,unittest,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
import pilot_entry_five as e
class Tests(unittest.TestCase):
 def test_outside_workspace_rejected(self):
  with self.assertRaises(ValueError):e.safe_folder('/tmp/forbidden')
 def test_missing_plan_cannot_launch(self):
  folder=ROOT/'pilot'/('absent_'+uuid.uuid4().hex)
  with self.assertRaisesRegex(ValueError,'missing sealed pilot plan'):e.check_plan(folder)
 def test_fixed_source_list_and_roster(self):
  self.assertEqual(len(e.ROSTER),5);self.assertEqual(len(set(e.ROSTER)),5);self.assertIn('pilot_entry_five.py',e.SOURCES);self.assertIn('cohort_loop.py',e.SOURCES)
if __name__=='__main__':unittest.main()
