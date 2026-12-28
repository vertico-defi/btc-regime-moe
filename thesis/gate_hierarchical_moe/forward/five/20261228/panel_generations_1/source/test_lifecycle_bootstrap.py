"""Connected cold start, process restart, stale panel and ownership-loss tests."""
import hashlib,json,sqlite3,subprocess,sys,unittest,uuid
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));sys.path.insert(0,str(HERE.parents[1]/'gate_moe_forward_expanded/src'))
import guard4b,production_journal as pj
from production_cohort_journal import CohortJournal
from cohort_engine import CohortEngine
from lifecycle_provider_fixture import SyntheticLifecycle
from ownership_lock_fixture import FixtureLock,ROOT
from successor_monitor import filter_sample
from test_production_integration import Model,ROSTER
class Tests(unittest.TestCase):
 def prepare(self):
  root=ROOT/'tmp/synthetic'/('bootstrap_'+uuid.uuid4().hex);root.mkdir(parents=True);p=root/'writer.lock';p.write_text('synthetic only\n');lock=FixtureLock(p);doc={'scope':'synthetic_only','status':'retirement_verified','lock_device':lock.identity[0],'lock_inode':lock.identity[1]};data=json.dumps(doc,sort_keys=True).encode();(root/'retirement.json').write_bytes(data);digest=hashlib.sha256(data).hexdigest();lock.close()
  signature={'schema':'five_production_v1','roster':list(ROSTER)};plan={'cohort_id':'five','roster':list(ROSTER),'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000}
  with patch.object(pj,'ROOT',root):
   journal=CohortJournal(root/'production/run',signature,'production');engine=CohortEngine(Model(),[0]*3,[1]*3);engine.arm('five',ROSTER);journal.record_arm(engine.snapshot(),plan);journal.close()
  return root,digest
 def child(self,root,digest,mode='normal'):
  p=subprocess.run([sys.executable,'-I','-B',str(HERE/'lifecycle_fixture_runner.py'),str(root),digest,mode],capture_output=True,text=True,timeout=20);self.assertEqual(p.returncode,0,p.stderr);return json.loads(p.stdout.splitlines()[-1])
 def test_cold_start_and_fresh_process_restart(self):
  root,digest=self.prepare();panel=root/'production/run/panel.json';self.assertFalse(panel.exists());first=self.child(root,digest);self.assertEqual(first['status'],'active_paper_clean_drain');self.assertTrue(first['heartbeat_verified']);old=json.loads(panel.read_text());self.assertFalse(old['running'])
  lock=FixtureLock(root/'writer.lock')
  try:
   life=SyntheticLifecycle(root,lock,digest,guard4b.identity,panel_path=panel);sample={'service_state':'inactive','monitor_count':0,'alerts':[],'warnings':[]};stale=life.observe(sample);self.assertEqual(stale['phase'],'after_retirement');self.assertFalse(stale['successor_heartbeat_fresh']);self.assertIn('successor_heartbeat_unconfirmed',filter_sample(sample,stale)[1])
  finally:lock.close()
  panel.rename(panel.with_name('panel.first.archived.json'));second=self.child(root,digest);self.assertEqual(second['status'],'active_paper_clean_drain');new=json.loads(panel.read_text());self.assertNotEqual(old['writer_pid'],new['writer_pid'])
  db=sqlite3.connect(root/'production/run/paper.sqlite3')
  try:self.assertEqual(db.execute('SELECT count(*) FROM sessions WHERE clean=1').fetchone()[0],2)
  finally:db.close()
 def test_lock_identity_loss_stops_without_clean_claim(self):
  root,digest=self.prepare();result=self.child(root,digest,'lose_lock');self.assertEqual(result['status'],'synthetic_ownership_loss_stopped');events=[json.loads(line) for line in (root/'production/run/process_events.jsonl').read_text().splitlines()];self.assertFalse(events[-1]['normal_drain'])
 def test_restart_preserves_old_panel_with_new_authenticated_generation(self):
  root,digest=self.prepare();run=root/'production/run';legacy=run/'panel.json';self.assertFalse(legacy.exists())
  def generation():
   p=subprocess.run([sys.executable,'-I','-B',str(HERE/'lifecycle_fixture_runner.py'),str(root),digest,'normal','generation'],capture_output=True,text=True,timeout=20);self.assertEqual(p.returncode,0,p.stderr);return json.loads(p.stdout.splitlines()[-1])
  first=generation();old=Path(first['panel']);old_bytes=old.read_bytes();self.assertTrue(first['heartbeat_verified']);self.assertFalse(json.loads(old_bytes)['running'])
  second=generation();new=Path(second['panel']);self.assertTrue(second['heartbeat_verified']);self.assertNotEqual(old,new);self.assertEqual(old.read_bytes(),old_bytes);self.assertNotEqual(json.loads(old_bytes)['writer_pid'],json.loads(new.read_bytes())['writer_pid']);self.assertFalse(legacy.exists())
 def test_untrusted_receipt_is_rejected(self):
  root,digest=self.prepare();lock=FixtureLock(root/'writer.lock')
  try:
   with self.assertRaises(ValueError):SyntheticLifecycle(root,lock,'0'*64,guard4b.identity,panel_path=root/'production/run/panel.json')
  finally:lock.close()
if __name__=='__main__':unittest.main()
