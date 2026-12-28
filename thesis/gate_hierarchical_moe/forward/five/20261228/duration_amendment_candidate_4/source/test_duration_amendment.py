"""Synthetic duration amendment checks, with no feed or scientific artifacts."""
import json,sqlite3,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import duration_amendment as a
class Tests(unittest.TestCase):
 def test_original_entry_only_changes_duration_and_validation(self):
  old=(a.HERE/'pilot_entry_five.py').read_text();new=(a.HERE/'pilot_entry_five_v2.py').read_text()
  self.assertEqual(new,old.replace('plan=check_plan(folder)','plan=check_plan(folder);__import__("duration_amendment").verify(folder)').replace('max_seconds=2400','max_seconds=7200'))
  self.assertEqual(new.count('max_seconds=7200'),1)
 def test_supervisor_only_changes_validation_and_entry(self):
  old=(a.HERE/'pilot_supervisor_five.py').read_text();new=(a.HERE/'pilot_supervisor_five_v2.py').read_text()
  self.assertEqual(new,old.replace("state.update(status='isolated_pilot_plan_ready',folder=str(folder))","__import__('duration_amendment').verify(folder);state.update(status='isolated_pilot_plan_ready',folder=str(folder))").replace("str(HERE/'pilot_entry_five.py')","str(HERE/'pilot_entry_five_v2.py')"))
 def test_binding_and_tamper_rejected(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);(p/'plan.json').write_text('{}');info={'first_session':'a','rejected_session':{'session':'b'}}
   d={'status':'approved_duration_only_120_minute_pilot','duration_seconds':7200,'original_plan_sha256':a.original.sha(p/'plan.json'),'original_source_sha256':{n:a.sha(a.HERE/n) for n in a.original.SOURCES},'source_sha256':{n:a.sha(a.HERE/n) for n in a.SOURCES},'rejected_attempt_evidence':info}
   tests=p/'DURATION_AMENDMENT_TESTS_V4.json';tests.write_text(json.dumps({'status':'pass_duration_amendment_synthetic_tests_only','source_sha256':d['source_sha256']}));d['tests_receipt_sha256']=a.sha(tests)
   receipt=p/a.RECEIPT;receipt.write_text(json.dumps(d))
   with patch.object(a,'ROOT',p),patch.object(a.original,'safe_folder',return_value=p),patch.object(a.original,'check_plan'),patch.object(a,'capacity'),patch.object(a,'evidence',return_value=info):
    self.assertEqual(a.verify(p)['duration_seconds'],7200)
    d['duration_seconds']=7201;receipt.write_text(json.dumps(d))
    with self.assertRaises(ValueError):a.verify(p)
    d['duration_seconds']=7200;d['source_sha256']['pilot_entry_five_v2.py']='bad';receipt.write_text(json.dumps(d))
    with self.assertRaises(ValueError):a.verify(p)
 def test_capacity_fails_when_preflight_or_growth_fails(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td);(p/'storage.jsonl').write_text(''.join(json.dumps({'wall_ms':i*60000,'pilot_database_bytes':i*1000})+'\n' for i in range(32)))
   report={'status':'pilot_preflight_pass_pending_independent_review','synthetic_own_operating_allowance_bytes':1000000,'required_free_bytes':25,'free_bytes':30}
   with patch.object(a.original,'evaluate',return_value=report):self.assertLess(a.capacity(p)['double_max_positive_sample_growth_for_2h_bytes'],1000000)
   report['synthetic_own_operating_allowance_bytes']=1
   with patch.object(a.original,'evaluate',return_value=report),self.assertRaises(ValueError):a.capacity(p)
   report['status']='pilot_preflight_not_passed'
   with patch.object(a.original,'evaluate',return_value=report),self.assertRaises(ValueError):a.capacity(p)
 def test_rejected_attempt_requires_real_recorded_gap_and_checkpoint_chain(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);folder=root/'run';folder.mkdir();(root/'pilot').mkdir()
   (root/'pilot/supervisor.json').write_text(json.dumps({'status':'pilot_supervisor_stopped_for_review','supervisor_pid':2147483645,'worker_pid':None,'returncode':0,'reason':'verification command failed: '+str(a.HERE/'assess_pilot_five.py'),'completed_sessions':['first'],'folder':str(folder)}))
   (folder/'plan.json').write_text('{}');(folder/'assessment_first.json').write_text(json.dumps({'status':'pass_pilot_data_reconstruction_only','session':'first','warmup_slots':18001,'longest_on_time_streak':3,'independent_scalar_oracle_policies':5,'first_next_slot_intents_checked':5}))
   (folder/'feed_events.jsonl').write_text(json.dumps({'event':'reconnect','utc_ms':2500})+'\n')
   events=[]
   for sid,pid in (('first',2147483646),('second',2147483647)):
    events.extend([{'event':'start','session_id':sid,'pid':pid,'start_ticks':1},{'event':'loop_exit','session_id':sid,'pid':pid,'start_ticks':1,'normal_drain':True}])
   (folder/'process_events.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in events))
   db=sqlite3.connect(folder/'paper.sqlite3');db.executescript('CREATE TABLE sessions(id TEXT,started_ms INTEGER,previous_checkpoint INTEGER,first_slot INTEGER,ended_ms INTEGER,final_checkpoint INTEGER,clean INTEGER); CREATE TABLE ticks(t INTEGER,bid TEXT,ask TEXT); CREATE TABLE decisions(t INTEGER,payload BLOB);');db.executemany('INSERT INTO sessions VALUES (?,?,?,?,?,?,?)',[('first',100,None,200,1000,900,1),('second',2000,900,2100,3000,2900,1)]);db.execute('INSERT INTO ticks VALUES (2500,NULL,NULL)');db.commit();db.close()
   with patch.object(a,'ROOT',root),patch.object(a.original,'safe_folder',return_value=folder):
    self.assertEqual(a.evidence(folder)['rejected_session']['session'],'second')
    (folder/'feed_events.jsonl').write_text('')
    with self.assertRaises(ValueError):a.evidence(folder)
if __name__=='__main__':unittest.main()
