"""Synthetic-only journal-driven handover rehearsal; no service backend."""
from handover_journal import HandoverJournal
class FixtureController:
 def __init__(self,folder,backend):
  if getattr(backend,'synthetic_fixture',None) is not True:raise ValueError('synthetic-only backend required')
  self.backend=backend;self.journal=HandoverJournal(folder,'synthetic')
 def step(self):
  facts=self.backend.observe();decision=self.journal.append(facts);action=decision['action']
  if action=='request_graceful_stop':self.backend.graceful_stop()
  elif action=='verify_final_checkpoint':self.backend.verify_final()
  elif action=='request_single_successor_enrollment':self.backend.enroll()
  elif action=='rollback_only_if_successor_absent':
   if facts['successor_absent'] is not True or facts['successor_enrolled'] is not False:raise ValueError('ambiguous successor ownership')
   self.backend.rollback()
  return decision
 def close(self):self.journal.close()
