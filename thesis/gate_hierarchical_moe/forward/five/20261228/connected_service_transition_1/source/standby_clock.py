"""Data-only successor clock; no feed, journal, portfolio action or launcher."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
from features import Clock,WARM
class StandbyClock:
 def __init__(self,mean,std):self.clock=Clock(mean,std);self.missed=0;self.eligible_minute=None;self.attached=False
 def tick(self,t,quote):
  if self.attached:raise ValueError('standby ownership transferred')
  previous=self.clock.last
  if previous is not None and t>previous+100:self.missed+=(t-previous)//100-1
  if quote is None:self.missed+=1
  row=self.clock.tick(t,quote)
  if quote is None or self.clock.streak<WARM:self.eligible_minute=None
  elif row is not None:self.eligible_minute=t
  return {'ready':self.ready(),'last_slot':self.clock.last,'missed':self.missed}
 def ready(self):
  t=self.clock.last
  return bool(t is not None and self.eligible_minute is not None and 0<=t-self.eligible_minute<60000 and self.clock.streak==WARM and len(self.clock.minutes)==31)
 def attach_fresh_engine(self,engine):
  if self.attached or not self.ready() or engine.last is not None or engine.cohorts or engine.pending or engine.faulted or engine.missed or engine.decisions:raise ValueError('standby or fresh engine not ready')
  if engine.models.hmm.t is not None or engine.models.hmm.q is not None:raise ValueError('regime filter must retain its fresh prior')
  engine.clock=self.clock;engine.last=self.clock.last;engine.missed=self.missed;self.attached=True
  return {'status':'standby_clock_attached_only','last_slot':engine.last,'missed':engine.missed,'limitations':['Does not enroll accounts or authorize a transition.','Caller must independently authenticate retirement, publisher, pilot and resource evidence.']}
