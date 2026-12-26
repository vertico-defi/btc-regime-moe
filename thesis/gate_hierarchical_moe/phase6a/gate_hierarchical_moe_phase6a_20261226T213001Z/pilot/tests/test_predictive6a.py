import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase6a_runner/src'))
import predictive6a as p
class Predictive(unittest.TestCase):
 def test_counts_bins_ties_and_reference(self):
  r=p.summarize(np.array([.5,.9,.1,1.]),np.ones(4,bool),np.array([1.,1.,0.,1.]))[0]
  self.assertEqual(r['count'],4);self.assertEqual(sum(x['count'] for x in r['reliability']),4);self.assertEqual(r['exact_ties'],1);self.assertEqual(r['reliability'][-1]['count'],2)
 def test_abstention_denominator(self):
  r=p.classification(np.array([.7,.3,.5]),np.ones(3,bool),np.array([1.,1.,0.]));self.assertEqual(r['called'],2);self.assertEqual(r['coverage'],2/3);self.assertEqual(r['long_recall_among_calls'],.5)
