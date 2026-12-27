import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from pilot_plan import expected_roster
from reference_roster import REFERENCE_SOURCE

class PilotPlanTest(unittest.TestCase):
 def test_subset_contains_independent_reference_labels_and_all_phase6a_seeds(self):
  roster=expected_roster();self.assertEqual(len(roster),33);self.assertEqual(len(set(roster)),33);self.assertTrue(set(REFERENCE_SOURCE)<=set(roster))
  for seed in (42,43,44):
   for policy in ('G','GC','H','S','P'):self.assertIn(f'6A.{policy}.p20.e{seed}',roster)

if __name__=='__main__':unittest.main()
