import unittest
import numpy as np
from forecast_scoring import score
class ScoreTests(unittest.TestCase):
 def test_counts_and_zeros(self):
  b=np.array([.8,.7,0.,.4]);p=np.array([.9,.1,.5,.5]);y=np.array([1,2,0,-1]);obs=np.array([1,1,1,0],bool);s,r=score(b,p,y,obs,cutoff=.5);self.assertEqual((s['observed'],s['hits'],s['censored'],s['tp'],s['tn']),(3,2,1,1,1));self.assertEqual(s['breakout_true_positive'],2);self.assertEqual(sum(x['count'] for x in r if x['kind']=='direction'),2);self.assertTrue(np.isfinite(s['joint_log_loss']))
 def test_no_hits_undefined(self):
  s,r=score([0.,0.],[.5,.5],[0,0],[1,1]);self.assertIsNone(s['direction_log_loss']);self.assertIsNone(s['accuracy']);self.assertEqual(s['joint_brier'],0.)
 def test_ties_and_selective(self):
  s,_=score([.9,.9,.9],[.5,.55,.45],[1,1,2],[1,1,1]);self.assertEqual(s['ties'],1);self.assertEqual(s['selective_calls'],2);self.assertEqual(s['selective_accuracy'],1.)
 def test_mask(self):
  s,_=score([.8,.8],[.9,.2],[1,2],[1,1],subset=[True,False]);self.assertEqual(s['observed'],1);self.assertEqual(s['hits'],1)
if __name__=='__main__':unittest.main()
