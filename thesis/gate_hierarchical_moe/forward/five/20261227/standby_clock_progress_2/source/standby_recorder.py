"""Persist a data-only standby clock; no feed, service or transition authority."""
from standby_clock import StandbyClock,WARM
from cohort_engine import CohortEngine
from production_recovery import restore
ROSTER=('VOL','NET','FIX','GATE','REG')
class StandbyRecorder:
 def __init__(self,journal,mean,std):
  if journal.last is not None or journal.restored_cohorts is not None or journal.session_id is None:raise ValueError('fresh active standby journal required')
  self.journal=journal;self.clock=StandbyClock(mean,std);self.transferred=False
 @classmethod
 def resume(cls,journal,mean,std,models):
  if journal.session_id is not None or journal.restored_cohorts is None:raise ValueError('closed committed standby journal required')
  engine=CohortEngine(models,mean,std,restored=journal.restored_cohorts)
  if engine.cohorts or engine.pending or engine.decisions or engine.faulted:raise ValueError('cannot resume an armed or active journal as standby')
  result=restore(engine,journal,mean,std)
  if result['filter_restored']:raise ValueError('standby unexpectedly contains a model decision')
  self=cls.__new__(cls);self.journal=journal;self.clock=StandbyClock(mean,std);self.clock.clock=engine.clock;self.clock.missed=engine.missed;self.transferred=False
  if engine.clock.streak==WARM and len(engine.clock.minutes)==31:self.clock.eligible_minute=engine.clock.minutes[-1][0]
  journal.start_session();return self
 def snapshot(self):return {'timestamp_ms':self.clock.clock.last,'missed':self.clock.missed,'decisions':0,'faulted':False,'pending':{},'cohorts':{}}
 def tick(self,t,quote):
  if self.transferred:raise ValueError('standby ownership transferred')
  status=self.clock.tick(t,quote);flush=t%500==0;snap=self.snapshot() if flush or t%86400000==0 else None
  self.journal.record_cohort(t,quote,None,[],snap,flush)
  return status
 def attach(self,engine,plan):
  if self.transferred or not self.clock.ready() or self.journal.last!=self.clock.clock.last or tuple(plan.get('roster',()))!=ROSTER or plan.get('cohort_id')!='five':raise ValueError('standby transfer not ready')
  if self.journal.db.in_transaction:self.journal.flush_cohort(self.snapshot())
  self.clock.attach_fresh_engine(engine)
  try:engine.arm('five',ROSTER);self.journal.record_arm(engine.snapshot(),plan)
  except BaseException:engine.faulted=True;raise
  self.transferred=True
  return {'status':'standby_persisted_and_armed_only','last_slot':engine.last,'limitations':['Requires independent transition authorization before calling.','Does not itself stop services or enroll accounts.']}
