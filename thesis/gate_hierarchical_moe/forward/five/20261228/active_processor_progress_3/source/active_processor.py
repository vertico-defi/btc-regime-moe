"""Candidate journal-backed five-account processor; no feed or launch authority."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
from cohort_engine import CohortEngine
from production_recovery import restore
ROSTER=('VOL','NET','FIX','GATE','REG')
class ActiveProcessor:
 def __init__(self,journal,models,mean,std):
  if journal.session_id is not None or journal.restored_cohorts is None:raise ValueError('closed committed production journal required')
  self.journal=journal;self.engine=CohortEngine(models,mean,std,restored=journal.restored_cohorts);self.draining=False;self.failed=False
  if self.engine.faulted or set(self.engine.cohorts)|set(self.engine.pending)!={'five'}:raise ValueError('missing or incompatible five-policy cohort')
  for c in self.engine.cohorts.values():
   if tuple(c['roster'])!=ROSTER:raise ValueError('active roster mismatch')
  for roster in self.engine.pending.values():
   if tuple(roster)!=ROSTER:raise ValueError('pending roster mismatch')
  self.recovery=restore(self.engine,journal,mean,std);journal.start_session()
 @classmethod
 def adopt_armed(cls,journal,engine):
  if journal.session_id is None or journal.db.in_transaction or journal.restored_cohorts is None or journal.last!=engine.last or engine.faulted or engine.cohorts or engine.pending!={'five':list(ROSTER)} or engine.snapshot()!=journal.restored_cohorts:raise ValueError('committed data-only standby arm required')
  if engine.models.hmm.t is not None or engine.models.hmm.q is not None:raise ValueError('armed HMM must retain its fresh prior')
  self=cls.__new__(cls);self.journal=journal;self.engine=engine;self.draining=False;self.failed=False;self.recovery={'status':'adopted_armed_standby_only'};return self
 def begin_drain(self):self.draining=True
 def tick(self,t,quote,wall,allow_new):
  if self.failed or type(allow_new) is not bool:raise ValueError('processor unavailable or invalid admission')
  try:
   action,events=self.engine.tick(t,quote,wall,allow_new=allow_new and not self.draining);flush=bool(action or events or t%500==0);self.journal.record_cohort(t,quote,action,events,self.engine.snapshot() if flush else None,flush)
   if self.engine.faulted:raise RuntimeError('active processor faulted; recovery review required')
   return action,events
  except BaseException:self.failed=True;raise
 def flat(self):
  return all(not(a.position or a.pending_side or a.pending_reason) for c in self.engine.cohorts.values() for a in c['accounts'].values())
 def close_clean(self):
  if self.failed or not self.draining or not self.flat():raise ValueError('cannot close while active, exposed or failed')
  if self.journal.db.in_transaction:self.journal.flush_cohort(self.engine.snapshot())
  self.journal.end_session(True);self.journal.close()
 def abort(self):self.journal.close()
