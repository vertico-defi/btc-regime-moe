import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from regime import Filter,predict
class Regime(unittest.TestCase):
 def test_neutrality_and_constant_gains(self):
  fit={'global':[0]*6,'hard':np.zeros((6,6)).tolist(),'soft':np.zeros((6,6)).tolist(),'pooled':np.zeros((6,6)).tolist(),'alpha':{'alpha':1}}
  p,h=predict(np.arange(6),np.ones(6),np.ones(6)/6,fit);np.testing.assert_array_equal(p,np.full(5,.5));np.testing.assert_array_equal(h,np.full((4,6),.5))
 def test_gap_resets_and_duplicate_rejected(self):
  f=Filter(np.ones(6)/6,np.eye(6),np.zeros((6,2)),np.ones((6,2)),np.zeros(2),np.ones(2));a,r=f.update(60000,[0,0]);self.assertTrue(r);b,r=f.update(120000,[0,0]);self.assertFalse(r);c,r=f.update(240000,[0,0]);self.assertTrue(r);np.testing.assert_array_equal(a,c)
  with self.assertRaises(ValueError):f.update(240000,[0,0])
if __name__=='__main__':unittest.main()

class Candidate(unittest.TestCase):
 def test_candidate_inventory_and_state_updates(self):
  from thin_path import Candidate
  class Reference:
   def predict(self,f,seed):return .3,.1,[0]*5,{name:{'p':.6,'experts':[.6]*4} for name in ('F','A','N','S','Aj','Nj')}
  fit={'global':[0]*6,'hard':np.zeros((6,6)).tolist(),'soft':np.zeros((6,6)).tolist(),'pooled':np.zeros((6,6)).tolist(),'alpha':{'alpha':1},'scale':[1]*6};f=Filter(np.ones(6)/6,np.eye(6),np.zeros((6,2)),np.ones((6,2)),np.zeros(2),np.ones(2));candidate=Candidate(Reference(),fit,f)
  row={'timestamp_ms':60000,'hmm_emission':[0,0],'signals':[0]*6,'original':{}};out=candidate.infer(row);self.assertEqual(len(out['predictions']),183);self.assertTrue(out['state_reset']);self.assertEqual(out['predictions']['6A.P.p20.e42']['call'],0);self.assertEqual(out['predictions']['3A.F.native.e42']['call'],1)
  from economic import Economic
  e=Economic([{'expert':i+1,'scale':1.,'gain':0.} for i in range(6)],{'weights':[.25]*4},{'weights':[1/6]*6},{'single_expert':1});candidate.econ=e;row['timestamp_ms']=120000;out=candidate.infer(row);self.assertEqual(len(out['predictions']),231);self.assertEqual(out['predictions']['5C.K6N.p20.e42']['direction'],.5)

class Economic(unittest.TestCase):
 def test_neutral_slot_and_activity(self):
  from economic import Economic
  heads=[{'expert':i+1,'scale':1.,'gain':(1. if i==4 else 0.)} for i in range(6)];m=Economic(heads,{'weights':[.25]*4},{'weights':[1/6]*6},{'single_expert':1});p,f=m.predict([1,0,0,0,1,0]);self.assertEqual(p['K6N'],.5);self.assertGreater(p['K6'],.5);self.assertAlmostEqual(p['ACT6'],(f[0]+f[4])/2);self.assertEqual(p['S'],.5)
