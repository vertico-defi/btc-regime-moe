"""Synthetic-only checks of five-policy selection and shared-bank enforcement."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import five_models as m
class H:
 def update(self,t,e):return np.array([1.,0,0,0,0,0]),False
class E:
 def predict(self,s):return {'E4':.6},np.array([.5,.5,.5,.6,.5,.5])
class R:
 def __init__(self,mismatch=False):self.mismatch=mismatch
 def predict(self,row,seed):
  assert seed==42
  a=[.4,.5,.6,.7];b=[.4,.5,.6,.8] if self.mismatch else a
  return .17,.5,None,{'S':{'p':.6},'F':{'p':.55,'experts':a,'weights':[.25]*4},'N':{'p':.45,'experts':b,'weights':[.1,.2,.3,.4]}}
class Tests(unittest.TestCase):
 def run_model(self,mismatch=False):
  model=m.FiveModels(R(mismatch),{'scale':1},H(),E())
  with patch.object(m,'predict',return_value=(np.array([.5,.5,.6,.5,.5]),np.ones((6,6))*.5)):
   return model.infer({'timestamp_ms':100,'hmm_emission':[],'signals':[],'original':{}})
 def test_exact_policies_and_thresholds(self):
  p=self.run_model()['predictions'];self.assertEqual(set(p),set(m.ROSTER));self.assertEqual([p[k]['call'] for k in m.ROSTER],[0,1,1,-1,0]);self.assertEqual([p[k]['threshold'] for k in m.ROSTER],[.2,.15,.15,.15,.2])
 def test_reject_different_shared_experts(self):
  with self.assertRaises(ValueError):self.run_model(True)
 def test_registered_threshold_edges(self):
  self.assertEqual(m.call(.15,.55,.15),(1,'LONG'))
  self.assertEqual(m.call(.15,.45,.15),(-1,'SHORT'))
  self.assertEqual(m.call(.149999,.9,.15),(0,'BREAKOUT'))
  self.assertEqual(m.call(.2,.5,.2),(0,'DIRECTION'))
  for bad in (float('nan'),float('inf'),-0.1,1.1):
   with self.assertRaises(ValueError):m.call(bad,.5,.2)
 def test_joint_probabilities_and_shared_features(self):
  p=self.run_model()['predictions']
  self.assertEqual(p['FIX']['experts'],p['GATE']['experts'])
  self.assertEqual(p['FIX']['breakout'],p['GATE']['breakout'])
  for item in p.values():self.assertAlmostEqual(sum(item['joint']),1.,places=14)
 def test_filter_gap_resets_and_future_cannot_change_past(self):
  from regime import Filter
  pi=np.ones(6)/6; transition=np.eye(6)*.8+np.ones((6,6))*(.2/6);mu=np.arange(12,dtype=float).reshape(6,2)/4;var=np.ones((6,2));make=lambda:Filter(pi,transition,mu,var,np.zeros(2),np.ones(2))
  a=make();b=make();qa,ra=a.update(0,[.1,.2]);qb,rb=b.update(0,[.1,.2]);np.testing.assert_array_equal(qa,qb);self.assertTrue(ra and rb)
  past_a,_=a.update(60000,[.2,.3]);past_b,_=b.update(60000,[.2,.3]);a.update(120000,[.4,.5]);b.update(120000,[-.4,-.5]);np.testing.assert_array_equal(past_a,past_b)
  after,reset=a.update(240000,[.8,.7]);fresh,_=make().update(240000,[.8,.7]);self.assertTrue(reset);np.testing.assert_allclose(after,fresh,rtol=0,atol=0)
  with self.assertRaises(ValueError):a.update(240000,[.8,.7])
if __name__=='__main__':unittest.main()
