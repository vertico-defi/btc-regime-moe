"""Synthetic readiness evidence tests; never inspects live services."""
import hashlib,json,sys,unittest,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
import standby_readiness as r
class Tests(unittest.TestCase):
 def setUp(self):
  self.root=ROOT/'tmp/synthetic'/('standby_readiness_'+uuid.uuid4().hex);src=self.root/'src';folder=self.root/'pilot/fixture';src.mkdir(parents=True);folder.mkdir(parents=True);(self.root/'SYNTHETIC_ONLY.txt').write_text('Synthetic prerequisite fixture, not real approval.\n');sources={}
  for name in r.REQUIRED_SOURCE|r.REQUIRED_TESTS:
   p=src/name;p.write_text('synthetic\n');sources[name]=hashlib.sha256(p.read_bytes()).hexdigest()
  suite={'status':'pass_synthetic_candidate_suite_only','source_sha256':sources,'tests':[{'test':n,'returncode':0} for n in r.REQUIRED_TESTS]};(self.root/r.SUITE).write_text(json.dumps(suite));ids=['a','b'];state={'status':'pilot_reconstruction_complete_independent_oracle_and_production_pending','worker_pid':None,'folder':str(folder),'completed_sessions':ids};(self.root/'pilot/supervisor.json').write_text(json.dumps(state));files={}
  for name in ['assessment_a.json','assessment_b.json','DASHBOARD_ISOLATION.json']:
   p=folder/name;p.write_text('{}');files[name]=hashlib.sha256(p.read_bytes()).hexdigest()
  (folder/'PILOT_RECOVERY_INDEPENDENT.json').write_text(json.dumps({'status':'pass_pilot_recovery_evidence_only','session_count':2,'worker_exit_and_locks_verified':True,'receipt_sha256':files}));self.pre=lambda:{'status':'pilot_preflight_pass_pending_independent_review','checks':{'all':True}};self.publisher=lambda:{'ActiveState':'active','MainPID':'123'}
 def test_all_synthetic_prerequisites(self):self.assertEqual(r.inspect(self.root,self.pre,self.publisher)['status'],'standby_prerequisites_pass_only')
 def test_source_pilot_capacity_and_publisher_fail_closed(self):
  p=self.root/'src/standby_worker.py';p.write_text('changed');self.assertFalse(r.inspect(self.root,self.pre,self.publisher)['checks']['candidate_synthetic_suite']);p.write_text('synthetic\n')
  self.assertFalse(r.inspect(self.root,lambda:{'status':'failed'},self.publisher)['checks']['unchanged_capacity_and_source_preflight']);self.assertFalse(r.inspect(self.root,self.pre,lambda:{'ActiveState':'inactive','MainPID':'0'})['checks']['legacy_publisher_active'])
  (self.root/'pilot/fixture/assessment_a.json').write_text('changed');self.assertFalse(r.inspect(self.root,self.pre,self.publisher)['checks']['pilot_independent_recovery'])
if __name__=='__main__':unittest.main()
