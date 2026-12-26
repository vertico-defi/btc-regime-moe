import unittest
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import diagnostic_addendum as a

def support(t, y, q, active=None):
    out=[]
    for k in range(6):
        w=q[:,k] if active is None else q[:,k]*active
        out.append({'mass':float(w.sum()),'supported':bool(w.sum()>0)})
    return out

class AddendumTests(unittest.TestCase):
    def test_pair_activity_and_empty(self):
        s=np.array([[1.,1,0,0,0,0],[1,0,0,0,0,0]])
        p=np.array([[.7,.3,.5,.5,.5,.5],[.6,.5,.5,.5,.5,.5]])
        r=a.pair_addendum(s,p,np.array([1,0]))
        self.assertEqual(len(r),15); self.assertEqual(r[0]['both_active'],1)
        self.assertAlmostEqual(r[0]['both_active_i_brier'],.09)
        self.assertAlmostEqual(r[0]['mean_absolute_probability_difference_both_active'],.4)
        self.assertEqual(r[-1]['missing_reason'],'no jointly active observations')
    def test_evaluation_rank_and_selection(self):
        t=np.array([1,2],dtype=np.int64); s=np.ones((2,6)); p=np.full((2,6),.5)
        p[:,0]=[.8,.2]; y=np.array([1,0]); q=np.full((2,6),1/6)
        selection=[{'supported':True,'selected_expert':1} for _ in range(6)]
        r=a.state_addendum(t,s,p,y,q,{'short':selection,'broad':selection},support)
        self.assertEqual(r[0]['evaluation_ranking'][0],1)
        self.assertLess(r[0]['selection_windows']['short']['selected_minus_equal'],0)
        self.assertTrue(r[0]['common_window_support'])
    def test_bad_values_rejected(self):
        with self.assertRaises(ValueError):
            a.pair_addendum(np.zeros((1,6)),np.full((1,6),2.),np.array([1]))

if __name__ == '__main__': unittest.main()
