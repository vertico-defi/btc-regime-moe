import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase6a_runner/src'))
import dependence6a
class Dependence(unittest.TestCase):
 def test_no_trades_gives_undefined(self):
  out=dependence6a.compute(np.zeros((1096,3,5)));self.assertIsNone(out['P-G']['leave_one_year_out'][0]['mean_sharpe_difference']);self.assertIsNone(out['P-GC']['by_year'][0]['paired_daily_difference_correlations'][0]['value'])
