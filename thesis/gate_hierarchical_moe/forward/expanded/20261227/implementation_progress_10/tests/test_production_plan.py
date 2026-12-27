import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from production_plan import check
ROOT=Path(__file__).resolve().parents[1]

class ProductionPlanTest(unittest.TestCase):
 def test_original_forward_directory_is_never_an_accepted_pilot(self):
  with self.assertRaises(ValueError):check(ROOT.parent/'gate_moe_forward/paper_state')

if __name__=='__main__':unittest.main()
