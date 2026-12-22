import unittest
import numpy as np
from diagnostics_phase3a import diversity,routing,influence

class TestDiagnostics(unittest.TestCase):
 def test_diversity_ties_opposing_and_duplicates(self):
  p=np.array([[.4,.6,.4,.5],[.6,.4,.6,.5]])
  r=diversity(p,{'all':np.array([1,1],bool)},{})
  one=next(x for x in r if (x['expert_left'],x['expert_right'])==('E1','E2'))
  self.assertEqual(one['side_disagreement'],2);self.assertEqual(one['opposing_threshold'],2);self.assertEqual(one['both_sides'],2)
  dup=next(x for x in r if (x['expert_left'],x['expert_right'])==('E1','E3'))
  self.assertTrue(dup['duplicate']);self.assertEqual(dup['mean_abs_difference'],0)
 def test_routing_fractional_ties_and_reject_invalid_weights(self):
  p=np.full((2,4),.5);mask={'all':np.ones(2,bool)}
  rows=routing(p,{'K':np.array([.25]*4)},mask,{})
  self.assertEqual(sum(x['fractional_max_utilisation'] for x in rows),1)
  for x in rows:self.assertAlmostEqual(x['mean_effective_experts'],4)
  with self.assertRaises(ValueError):routing(p,{'K':np.array([.5]*4)},mask,{})
 def test_influence_crosstab_and_abstention(self):
  p={'N':np.array([.6,.4,.5]),'A':np.array([.4,.4,.6]),'K':np.array([.5,.4,.6]),'F':np.array([.6,.4,.5])}
  row=influence(p,{'all':np.ones(3,bool)},{})[0]
  self.assertEqual(row['opposing_calls'],1);self.assertEqual(row['threshold_changes'],2);self.assertEqual(row['N_1_other_-1'],1);self.assertEqual(row['N_0_other_1'],1)
