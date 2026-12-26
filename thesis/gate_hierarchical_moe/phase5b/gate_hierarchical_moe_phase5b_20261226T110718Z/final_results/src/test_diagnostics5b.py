import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import diagnostics5b as d
class Diagnostics(unittest.TestCase):
 def test_neutral_bank(self):
  S=np.zeros((8,6));F=np.full((8,6),.5);y=np.arange(8)%2;r=d.complementarity(S,F,y);self.assertEqual(r['all_neutral'],8);self.assertEqual(len(r['pairs']),15);self.assertIsNone(r['pairs'][0]['forecast_correlation']);self.assertTrue(all(x['drop_minus_full']==0 for x in r['leave_one_out']))
 def test_reachability_boundaries(self):
  F=np.array([[.45,.5,.5,.5],[.44,.5,.5,.5],[.5,.55,.5,.5],[.5,.56,.5,.5],[.44,.56,.5,.5],[.5,.5,.5,.5]]);b=np.array([.2,.2,.2,.2,.199,.2]);v=d.reachability(F,b,np.ones(6,bool));self.assertEqual(v['p20'],5);self.assertEqual(v['reachable'],4);self.assertEqual(v['threshold_only'],2);self.assertEqual(v['both_directions'],0)
if __name__=='__main__':unittest.main()
