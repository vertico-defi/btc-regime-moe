import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from cohort_engine import CohortEngine

class Models:
 def __init__(self):self.bad=False
 def infer(self,row):return {'state':[1,0,0,0,0,0],'state_reset':False,'predictions':{'a':{'call':2 if self.bad else 1},'b':{'call':-1}}}
def q(t):return {'bid':'100','ask':'102','bid_size':'1','ask_size':'2','mid':'101','exchange_ms':t,'receive_ms':t}

class CohortTest(unittest.TestCase):
 def test_additive_cohort_does_not_change_existing_accounts(self):
  a=CohortEngine(Models(),[0]*3,[1]*3);b=CohortEngine(Models(),[0]*3,[1]*3);a.arm('first',['a','b']);b.arm('first',['a','b'])
  for t in range(0,1800200,100):a.tick(t,q(t),lambda:t);b.tick(t,q(t),lambda:t)
  self.assertEqual(a.cohorts['first']['t0'],1800000);b.arm('second',['a','b'])
  for t in range(1800200,1860100,100):a.tick(t,q(t),lambda:t);action,_=b.tick(t,q(t),lambda:t)
  self.assertEqual(action['enrolled'],['second']);self.assertEqual(b.cohorts['second']['t0'],1860000)
  self.assertEqual({k:v.to_dict() for k,v in a.cohorts['first']['accounts'].items()},{k:v.to_dict() for k,v in b.cohorts['first']['accounts'].items()})
  self.assertEqual(b.cohorts['second']['accounts']['a'].cash,10000.0);self.assertEqual(b.cohorts['second']['accounts']['a'].pending_side,1)
  restored=CohortEngine(Models(),[0]*3,[1]*3,restored=b.snapshot());self.assertEqual(restored.clock.streak,0);self.assertEqual(set(restored.cohorts),{'first','second'})
 def test_late_batch_does_not_enroll_and_invalid_output_fails_closed(self):
  model=Models();e=CohortEngine(model,[0]*3,[1]*3);e.arm('new',['a'])
  for t in range(0,1800100,100):action,_=e.tick(t,q(t),lambda:t,allow_new=False)
  self.assertFalse(action['on_time']);self.assertIn('new',e.pending);self.assertEqual(e.cohorts,{})
  for t in range(1800100,1860100,100):action,_=e.tick(t,q(t),lambda:t+100)
  self.assertFalse(action['on_time']);self.assertIn('new',e.pending);self.assertEqual(e.cohorts,{})
  model.bad=True
  for t in range(1860100,1920100,100):action,_=e.tick(t,q(t),lambda:t)
  self.assertTrue(e.faulted);self.assertFalse(action['on_time']);self.assertIn('new',e.pending);self.assertEqual(e.cohorts,{})
 def test_duplicate_identity_is_rejected(self):
  e=CohortEngine(Models(),[0]*3,[1]*3);e.arm('one',['a'])
  with self.assertRaises(ValueError):e.arm('one',['b'])
  with self.assertRaises(ValueError):e.arm('two',['a','a'])

if __name__=='__main__':unittest.main()
