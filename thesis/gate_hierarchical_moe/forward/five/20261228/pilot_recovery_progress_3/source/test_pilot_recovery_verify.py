"""Pure synthetic checks for pilot recovery evidence validation."""
import copy,fcntl,json,sqlite3,sys,unittest,uuid,zlib
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify_pilot_recovery as v
from verify_pilot_recovery import sessions_check,assessment_check
class Tests(unittest.TestCase):
 def setUp(self):self.rows=[('a',1,None,100,2,200,1),('b',3,200,300,4,400,1)];self.doc={'status':'pass_pilot_data_reconstruction_only','session':'a','warmup_slots':18001,'longest_on_time_streak':3,'independent_scalar_oracle_policies':5,'first_next_slot_intents_checked':5}
 def test_restart_chain(self):self.assertEqual(sessions_check(self.rows,['a','b'])['restart_previous_checkpoint'],200)
 def test_bad_chain_fails(self):
  for row in [('b',3,199,300,4,400,1),('b',3,200,200,4,400,1),('b',1,200,300,4,400,1),('b',3,200,300,4,400,0)]:
   with self.assertRaises(ValueError):sessions_check([self.rows[0],row],['a','b'])
  with self.assertRaises(ValueError):sessions_check(self.rows,['a','a'])
 def test_intermediate_attempt_requires_continuous_checkpoint_chain(self):
  rows=[self.rows[0],self.rows[1],('c',5,400,500,6,600,1)];result=sessions_check(rows,['a','c']);self.assertEqual(result['intermediate_session_count'],1)
  bad=list(rows);bad[2]=('c',5,399,500,6,600,1)
  with self.assertRaises(ValueError):sessions_check(bad,['a','c'])
 def test_rejected_attempt_needs_recorded_feed_gap_and_short_streak(self):
  folder=Path(__file__).resolve().parents[1]/'tmp/synthetic'/('rejected_pilot_'+uuid.uuid4().hex);folder.mkdir();(folder/'SYNTHETIC_ONLY.txt').write_text('Synthetic rejected-session fixture.\n');(folder/'feed_events.jsonl').write_text(json.dumps({'event':'reconnect','utc_ms':2500})+'\n');db=sqlite3.connect(':memory:');db.execute('CREATE TABLE ticks(t INTEGER,bid TEXT,ask TEXT)');db.execute('CREATE TABLE decisions(t INTEGER,payload BLOB)');db.execute('INSERT INTO ticks VALUES (2500,NULL,NULL)');row=('b',2000,1000,2000,5000,4000,1)
  try:
   self.assertEqual(v.audit_rejected_session(db,folder,row)['status'],'rejected_recorded_feed_gap_and_insufficient_batch_streak');(folder/'feed_events.jsonl').write_text('')
   with self.assertRaises(ValueError):v.audit_rejected_session(db,folder,row)
  finally:db.close()
 def test_assessment_checks(self):
  assessment_check(self.doc,'a')
  for key,val in [('status','pass_synthetic_data_reconstruction_only'),('warmup_slots',18000),('longest_on_time_streak',2),('independent_scalar_oracle_policies',4),('first_next_slot_intents_checked',4)]:
   d=copy.deepcopy(self.doc);d[key]=val
   with self.assertRaises(ValueError):assessment_check(d,'a')
 def test_full_fixture_and_held_writer_lock(self):
  root=Path(__file__).resolve().parents[1]/'tmp/synthetic'/('recovery_audit_'+uuid.uuid4().hex);folder=root/'pilot/fixture';folder.mkdir(parents=True)
  (root/'pilot/supervisor.json').write_text(json.dumps({'status':'pilot_reconstruction_complete_independent_oracle_and_production_pending','worker_pid':None,'folder':str(folder),'completed_sessions':['a','b']}))
  db=sqlite3.connect(folder/'paper.sqlite3');db.execute('CREATE TABLE sessions(id TEXT,started_ms INTEGER,previous_checkpoint INTEGER,first_slot INTEGER,ended_ms INTEGER,final_checkpoint INTEGER,clean INTEGER)');db.executemany('INSERT INTO sessions VALUES(?,?,?,?,?,?,?)',self.rows);db.commit();db.close()
  for sid,pid in [('a',1000000000),('b',1000000001)]:
   doc=dict(self.doc,session=sid);(folder/('assessment_'+sid+'.json')).write_text(json.dumps(doc))
   with (folder/'process_events.jsonl').open('a') as f:
    for event in ('start','loop_exit'):f.write(json.dumps({'session_id':sid,'pid':pid,'start_ticks':1,'event':event,'normal_drain':True})+'\n')
  (folder/'DASHBOARD_ISOLATION.json').write_text(json.dumps({'status':'pass_pilot_dashboard_isolation_only','before_slot_ms':1,'after_slot_ms':2,'accepted_messages_before':1,'accepted_messages_after':2}))
  (folder/'launch.lock').touch();(folder/'writer.lock').touch()
  with patch.object(v,'ROOT',root):
   with (folder/'writer.lock').open('r') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    with self.assertRaises(BlockingIOError):v.main(synthetic=True)
    self.assertFalse((folder/'PILOT_RECOVERY_INDEPENDENT.json').exists())
   v.main(synthetic=True);self.assertEqual(json.loads((folder/'PILOT_RECOVERY_INDEPENDENT.json').read_text())['status'],'pass_synthetic_pilot_recovery_only')
if __name__=='__main__':unittest.main()
