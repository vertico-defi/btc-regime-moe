"""Exercise the shared lifecycle against a stopped real synthetic service."""
import hashlib,json,os,sqlite3,subprocess,sys,time,unittest,uuid
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
import guard4b,service_identity
from systemd_service_fixture import FixtureService
from cooperative_lease_fixture import Lease
from final_checkpoint_identity import _capture,verified_interim
from production_lifecycle import RetirementEvidence,LifecycleCore,standby_panel_matches
from successor_monitor import filter_sample

def build_evidence(root,service,lease,writer_args=None):
 args=writer_args or ('nonexistent_synthetic_writer.py',str(root));observe=lambda:service_identity.observe_retired(service.unit,root,args,lease,require_disabled=False)
 sources=[]
 for name in ('statement.py','account.py','monitor.py'):
  p=root/name;p.write_text('# synthetic source\n');sources.append(p)
 source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
 signature={'schema':1,'mode':'PAPER','fees':0,'arms':['F','A','N','S','Aj','Nj'],'seeds':[42,43,44]}
 accounts={f'{a}.{s}':{'position':0,'pending_side':0,'pending_reason':None,'halted':False,'last_ms':60000} for a in signature['arms'] for s in signature['seeds']};checkpoint={'t':60000,'accounts':accounts}
 dbpath=root/'paper.sqlite3';db=sqlite3.connect(dbpath)
 try:
  db.executescript('CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT);CREATE TABLE grid(t INTEGER PRIMARY KEY);');db.executemany('INSERT INTO meta VALUES (?,?)',[('signature',json.dumps(signature)),('checkpoint',json.dumps(checkpoint))]);db.execute('INSERT INTO grid VALUES (60000)');db.commit()
 finally:db.close()
 base=root/'evidence';base.mkdir();interimdir=base/'interim';interimdir.mkdir();snap=interimdir/'committed_snapshot.json';snap.write_text(json.dumps({'kind':'interim_not_final','signature':signature,'source_code_sha256':source_hashes,'checkpoint':{'t':50000}}))
 manifest=interimdir/'V2_MANIFEST.json';manifest.write_text(json.dumps({snap.name:hashlib.sha256(snap.read_bytes()).hexdigest()}));verification={'status':'pass_interim_v2_with_disclosed_drawdown_limit','accounts':18,'manifest_sha256':hashlib.sha256(manifest.read_bytes()).hexdigest(),'snapshot_sha256':hashlib.sha256(snap.read_bytes()).hexdigest()};(interimdir/'INTERIM_V2_VERIFICATION.json').write_text(json.dumps(verification))
 interim=verified_interim(base,interimdir);binding={k:interim[k] for k in ('cutoff_ms','snapshot_sha256','manifest_sha256')};receipt=base/'final_identity.json'
 _capture(dbpath,receipt,60000,observe,sources,expected_signature=signature,expected_sources=source_hashes,interim_binding=binding)
 digest=hashlib.sha256(receipt.read_bytes()).hexdigest();evidence=RetirementEvidence(lease,dbpath,receipt,digest,interim,sources,observe)
 return {'args':args,'observe':observe,'sources':sources,'dbpath':dbpath,'interim':interim,'receipt':receipt,'digest':digest,'evidence':evidence}

class Tests(unittest.TestCase):
 def setUp(self):
  os.umask(0o077);self.root=ROOT/'tmp/synthetic'/('production_lifecycle_'+uuid.uuid4().hex);self.root.mkdir(mode=0o700,parents=True)
  self.service=FixtureService();self.service.create();self.service.stop();lock=self.root/'writer.lock';lock.write_text('synthetic only\n')
  self.lease=Lease(lock,lambda:True,lambda:{'service_state':'inactive','monitor_count':0})
  for key,value in build_evidence(self.root,self.service,self.lease).items():setattr(self,key,value)
  self.panel=self.root/'panel.json'
 def tearDown(self):
  if self.service.created:self.service.stop()
  if not self.lease.file.closed:self.lease.close()
 def life(self,standby_check=None):return LifecycleCore(self.evidence,self.panel,guard4b.identity,standby_check=standby_check)
 def panel_data(self,scope,running=True):return {'scope':scope,'running':running,'writer_pid':os.getpid(),'last_slot_ms':time.time_ns()//1000000}
 def write(self,path,value):path.write_text(json.dumps(value));os.chmod(path,0o600)
 def test_cold_start_stale_active_and_actual_heartbeat(self):
  life=self.life();cold=life.observe({});self.assertEqual(cold['phase'],'bootstrapping');self.assertFalse(cold['successor_heartbeat_fresh'])
  self.write(self.panel,self.panel_data('PAPER ACTIVE',False));stale=life.observe({});self.assertEqual(stale['phase'],'after_retirement');self.assertFalse(stale['successor_heartbeat_fresh'])
  sample={'service_state':'inactive','monitor_count':0,'alerts':[],'warnings':[]};self.assertIn('successor_heartbeat_unconfirmed',filter_sample(sample,stale)[1])
  self.write(self.panel,self.panel_data('PAPER ACTIVE'));fresh=life.observe({});self.assertEqual(fresh['phase'],'after_retirement');self.assertTrue(fresh['successor_heartbeat_fresh'])
  self.service.create();restarted=life.observe({});self.assertFalse(restarted['retirement_verified']);self.assertIn('handover_authorization_unverified',filter_sample(sample,restarted)[1]);self.service.stop()
  self.lease.close();self.assertFalse(life.assert_owner())
 def test_standby_panel_never_claims_active_heartbeat(self):
  pid=os.getpid();ticks=guard4b.identity(pid)['ticks'];state=self.root/'standby.json';data=self.panel_data('DATA-ONLY STANDBY');data.update(accounts=0,ready=True,risk={'alerts':[]});self.write(self.panel,data);self.write(state,{'status':'data_only_standby_running','folder':str(self.root),'worker_pid':pid,'worker_start_ticks':ticks})
  check=lambda panel,p,t:standby_panel_matches(panel,state,self.root,p,t,guard4b.identity)
  life=self.life(check);result=life.observe({});self.assertEqual(result['phase'],'bootstrapping');self.assertFalse(result['successor_heartbeat_fresh'])
  data['last_slot_ms']-=5000;self.write(self.panel,data);self.assertEqual(life.observe({})['phase'],'after_retirement')
 def test_receipt_or_source_tampering_fails_closed(self):
  self.assertTrue(self.evidence.fast());self.receipt.write_text('{}');self.assertFalse(self.evidence.fast())
  self.assertFalse(self.evidence.slow())
 def test_original_checkpoint_change_fails_slow_observation(self):
  self.assertTrue(self.evidence.slow());db=sqlite3.connect(self.dbpath)
  try:db.execute("UPDATE meta SET v=v||' ' WHERE k='checkpoint'");db.commit()
  finally:db.close()
  self.assertTrue(self.evidence.fast());self.assertFalse(self.evidence.slow())
 def test_original_source_change_fails_slow_observation(self):
  self.assertTrue(self.evidence.slow());self.sources[0].write_text('# changed synthetic source\n');self.assertFalse(self.evidence.slow())
 def test_service_observation_timeout_fails_closed(self):
  with patch.object(self.evidence,'observer',side_effect=subprocess.TimeoutExpired('fixture',1)):
   self.assertFalse(self.evidence.slow())
 def test_bootstrap_expires_without_a_real_heartbeat(self):
  clock=[10.];life=LifecycleCore(self.evidence,self.panel,guard4b.identity,monotonic=lambda:clock[0]);self.assertEqual(life.observe({})['phase'],'bootstrapping');clock[0]+=9
  state=life.observe({});self.assertEqual(state['phase'],'after_retirement');self.assertFalse(state['successor_heartbeat_fresh'])
 def test_active_original_service_cannot_authenticate_retirement(self):
  self.service.create()
  with self.assertRaisesRegex(ValueError,'not confirmed inactive'):RetirementEvidence(self.lease,self.dbpath,self.receipt,self.digest,self.interim,self.sources,self.observe)

if __name__=='__main__':unittest.main()
