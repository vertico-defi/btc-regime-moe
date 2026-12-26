import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import score_stage5b as s
class Score(unittest.TestCase):
 def test_observed_hits_neither_and_unknown_are_separate(self):
  b=np.array([.2,.3,.1,.4]);p=np.array([.5,.7,.4,.9]);y=np.array([1,0,2,-1]);obs=np.array([1,1,1,0],dtype=bool)
  rows=s.metrics(b,p,1.,y,obs,{'all':np.ones(4,bool),'own':b>=.2});self.assertEqual(len(rows),4)
  self.assertEqual((rows[0]['observed'],rows[0]['unknown'],rows[0]['observed_hits']),(3,1,2));self.assertEqual(rows[0]['joint']['n'],3);self.assertEqual(rows[2]['observed_hits'],1)
 def test_ll01_dated_sufficient_statistics(self):
  t=np.array([0,60000,86400000,86460000],dtype=np.int64);b=np.array([.2,.19,.3,.9]);a=np.array([.7,.7,.3,.8]);z=np.full(4,.5);y=np.array([1,1,2,-1]);obs=np.array([1,1,1,0],dtype=bool)
  r=s.ll_daily(t,0,2,b,a,z,y,obs);self.assertTrue(np.array_equal(r['count'],[1,1]));self.assertTrue(np.all(r['loss_difference_sum']<0))
  with self.assertRaises(ValueError):s.ll_daily(t,0,2,np.full(4,np.nan),a,z,y,obs)
if __name__=='__main__':unittest.main()
