"""Synthetic standby causality and fresh-HMM checks; no network or orders."""
import sys,types,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
from standby_clock import StandbyClock,WARM
from cohort_engine import CohortEngine
class Fake:
 def __init__(self):self.hmm=types.SimpleNamespace(t=None,q=None)
 def infer(self,row):raise AssertionError('standby must not invoke a model')
def quote(t):return {'exchange_ms':t,'receive_ms':t,'id':str(t),'bid':'99','bid_size':'1','ask':'101','ask_size':'1','mid':'100'}
class Tests(unittest.TestCase):
 def test_warm_attach_and_gap_reset(self):
  s=StandbyClock([0]*3,[1]*3);engine=CohortEngine(Fake(),[0]*3,[1]*3)
  with self.assertRaises(ValueError):s.attach_fresh_engine(engine)
  for i in range(WARM):s.tick(i*100,quote(i*100))
  self.assertTrue(s.ready());old=s.clock.last;s.attach_fresh_engine(engine);self.assertEqual(engine.last,old);self.assertFalse(engine.cohorts);self.assertIsNone(engine.models.hmm.t)
  with self.assertRaises(ValueError):s.tick(old+200,quote(old+200))
 def test_prior_cannot_be_advanced(self):
  s=StandbyClock([0]*3,[1]*3)
  for i in range(WARM):s.tick(i*100,quote(i*100))
  engine=CohortEngine(Fake(),[0]*3,[1]*3);engine.models.hmm.t=0
  with self.assertRaises(ValueError):s.attach_fresh_engine(engine)
  last=s.clock.last;s.tick(last+200,quote(last+200));self.assertFalse(s.ready());self.assertEqual(s.missed,1)
if __name__=='__main__':unittest.main()
