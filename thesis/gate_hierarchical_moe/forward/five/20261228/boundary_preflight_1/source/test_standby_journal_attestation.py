"""Synthetic empty-standby journal and exclusive-lock attestation checks."""
import json,os,sys,time,unittest,uuid
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
import production_journal as pj,service_identity,standby_journal_attestation as a
from production_cohort_journal import CohortJournal
from standby_recorder import StandbyRecorder,ROSTER
from test_standby_recorder import quote
class Tests(unittest.TestCase):
 def setUp(self):
  self.root=ROOT/'tmp/synthetic'/('standby_attestation_'+uuid.uuid4().hex);self.root.mkdir(mode=0o700,parents=True);self.patch=patch.object(pj,'ROOT',self.root);self.patch.start();self.base=self.root/'production';self.folder=self.base/'run';self.j=CohortJournal(self.folder,{'schema':'five_production_v1','roster':list(ROSTER)},'production');self.j.start_session();self.rec=StandbyRecorder(self.j,[0]*3,[1]*3);self.t=(time.time_ns()//1000000//500)*500;self.rec.tick(self.t,quote(self.t));self.pid=os.getpid();self.args=('synthetic-worker',);self.info={'pid':self.pid,'ticks':42,'uid':os.getuid(),'state':'S','cwd':str(self.root),'args':list(self.args)};self.state={'status':'data_only_standby_running','folder':str(self.folder),'worker_pid':self.pid,'worker_start_ticks':42};self.panel={'scope':'DATA-ONLY STANDBY','running':True,'writer_pid':self.pid,'accounts':0,'last_slot_ms':self.t}
 def tearDown(self):self.j.close();self.patch.stop()
 def check(self,*,identity=None,lockcheck=None,now=None):return a._check(self.base,self.state,self.panel,identity or (lambda pid:dict(self.info)),lockcheck or service_identity.owner_is_held,self.t if now is None else now,self.args,self.root)
 def test_empty_standby_and_real_fixture_lock(self):
  result=self.check();self.assertEqual(result['status'],'standby_empty_journal_and_lock_verified_only');self.assertEqual(result['counts'],{'decisions':0,'events':0,'cohort_plans':0})
 def test_unverified_lock_stale_panel_and_changed_identity_rejected(self):
  with self.assertRaisesRegex(ValueError,'lock not confirmed'):self.check(lockcheck=lambda p,pid:False)
  with self.assertRaisesRegex(ValueError,'freshness'):self.check(now=self.t+3001)
  changed=dict(self.info,ticks=43)
  with self.assertRaisesRegex(ValueError,'identity differs'):self.check(identity=lambda pid:changed)
 def test_any_recorded_trading_event_fails_closed(self):
  self.j.db.execute('INSERT INTO events VALUES(?,?,?,?)',(self.t,'synthetic',0,b'{}'));self.j.db.commit()
  with self.assertRaisesRegex(ValueError,'trading records'):self.check()
 def test_generation_tamper_fails_closed(self):
  p=self.base/'generation.json';data=json.loads(p.read_bytes());data['signature_sha256']='0'*64;p.write_text(json.dumps(data))
  with self.assertRaisesRegex(ValueError,'fingerprint differs'):self.check()
if __name__=='__main__':unittest.main()
