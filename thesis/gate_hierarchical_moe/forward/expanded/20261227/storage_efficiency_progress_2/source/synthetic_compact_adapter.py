"""Synthetic-only adapter connecting the compact store to the async feed loop."""
import json,uuid,zlib
from compact_recovery_fixture import CompactFixture,encode
class SyntheticCompactAdapter:
 def __init__(self,folder,signature,scope,roster):
  if scope!='synthetic':raise ValueError('compact adapter is restricted to synthetic fixtures')
  initial={'timestamp_ms':None,'missed':0,'decisions':0,'faulted':False,'pending':{},'cohorts':{}};self.store=CompactFixture(folder,roster,initial=initial);self.db=self.store.db;self.last=self.store.last;self.session_id=None
  try:
   self.db.execute('CREATE TABLE IF NOT EXISTS fixture_sessions(id TEXT PRIMARY KEY,started_cursor INTEGER,final_cursor INTEGER,clean INTEGER)');stored=self.store.get('adapter_signature');expected=encode({'scope':'synthetic_compact_adapter_v1','signature':signature})
   if stored is None:self.store.set('adapter_signature',expected);self.db.commit();self.restored_cohorts=None
   elif stored!=expected:raise ValueError('synthetic adapter signature mismatch')
   else:self.restored_cohorts=self.store.recover()
  except BaseException:self.store.close();raise
 def record_arm(self,state,plan):
  if self.store.last is not None or self.restored_cohorts is not None or state['timestamp_ms'] is not None or set(state['pending'])!={'fixture'} or state['cohorts'] or plan['cohort_id']!='fixture' or plan['roster']!=state['pending']['fixture'] or plan['initial_wealth']!=10000:raise ValueError('only the initial synthetic cohort may be armed')
  self.store.set('checkpoint',zlib.compress(encode(state),6));self.db.commit();self.restored_cohorts=state
 def start_session(self):
  if self.session_id is not None:raise ValueError('synthetic session already active')
  self.session_id=uuid.uuid4().hex;self.db.execute('INSERT INTO fixture_sessions VALUES(?,?,?,?)',(self.session_id,self.store.last,None,None));self.db.commit();return self.session_id
 def record_cohort(self,t,quote,action,events,state,flush=False):
  self.store.record(t,quote,action,events,state);self.last=self.store.last
 def flush_cohort(self,state):
  if state['timestamp_ms']!=self.store.last:raise ValueError('synthetic flush clock mismatch')
  self.store.flush()
 def end_session(self,clean):
  if self.session_id is None or type(clean) is not bool:raise ValueError('synthetic session missing')
  self.db.execute('UPDATE fixture_sessions SET final_cursor=?,clean=? WHERE id=?',(self.store.last,int(clean),self.session_id));self.db.commit();self.session_id=None
 def close(self):self.store.close()
