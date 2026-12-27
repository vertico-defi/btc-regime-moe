import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from paper_core import Engine
class Model:
 def infer(self,row):return {'state':[1,0,0,0,0,0],'state_reset':False,'predictions':{'a':{'call':1},'b':{'call':-1}}}
def q(t):return {'bid':'100','ask':'102','bid_size':'1','ask_size':'2','mid':'101','exchange_ms':t,'receive_ms':t}
class EngineTests(unittest.TestCase):
 def warm(self,wall,allowed=True):
  e=Engine(Model(),['a','b'],[0]*3,[1]*3);act=None
  for t in range(0,1800100,100):act,_=e.tick(t,q(t),wall,allowed)
  return e,act
 def test_independent_simultaneous_and_next_slot(self):
  e,act=self.warm(lambda:1800000);self.assertTrue(act['on_time']);self.assertEqual(e.accounts['a'].pending_side,1);self.assertEqual(e.accounts['b'].pending_side,-1);_,events=e.tick(1800100,q(1800100),lambda:1800100);self.assertEqual([x['event'] for x in events],['entry','entry']);self.assertEqual(e.accounts['a'].position,1);self.assertEqual(e.accounts['b'].position,-1)
 def test_late_suppresses_both(self):
  e,act=self.warm(lambda:1800100);self.assertFalse(act['on_time']);self.assertEqual(e.accounts['a'].pending_side,0);self.assertEqual(e.accounts['b'].pending_side,0)
 def test_restored_account_requires_new_warmup(self):
  e,_=self.warm(lambda:1800000);e.tick(1800100,q(1800100),lambda:1800100);copy=Engine(Model(),['a','b'],[0]*3,[1]*3,restored=e.snapshot());self.assertEqual(copy.clock.streak,0);self.assertEqual(copy.accounts['a'].position,1)
 def test_model_failure_preserves_position_management(self):
  e,_=self.warm(lambda:1800000);e.tick(1800100,q(1800100),lambda:1800100)
  class Broken:
   def infer(self,row):raise ValueError('inference failed')
  e.models=Broken()
  for t in range(1800200,1860100,100):action,_=e.tick(t,q(t),lambda:1860000)
  self.assertTrue(e.faulted);self.assertFalse(action['on_time']);self.assertEqual(e.accounts['a'].last_ms,1860000);self.assertEqual(e.accounts['a'].position,1)
