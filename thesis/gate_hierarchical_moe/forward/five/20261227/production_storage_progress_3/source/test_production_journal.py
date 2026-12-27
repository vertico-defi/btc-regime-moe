"""Isolated fixture tests; no production journal or service is opened."""
import fcntl,select,signal,subprocess,sys,unittest,uuid
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import production_journal as p
import production_cohort_journal as c
class Tests(unittest.TestCase):
 def setUp(self):
  self.root=Path(__file__).resolve().parents[1]/'tmp/synthetic'/('production_journal_'+uuid.uuid4().hex);self.root.mkdir(parents=True);self.folder=self.root/'production/run';self.signature={'schema':'five_production_v1','roster':['VOL','NET','FIX','GATE','REG']};self.patch=patch.object(p,'ROOT',self.root);self.patch.start()
 def tearDown(self):self.patch.stop()
 def test_writer_lock_commit_and_interruption_recovery(self):
  j=p.Journal(self.folder,self.signature,'production');j.start_session()
  with self.assertRaises((BlockingIOError,OSError)):p.Journal(self.folder,self.signature,'production')
  j.record(100,None,None,[],{'timestamp_ms':100,'accounts':{}},True);j.record(200,None,None,[],None,False);j.close()
  k=p.Journal(self.folder,self.signature,'production');self.assertEqual(k.last,100);self.assertEqual(k.restored['timestamp_ms'],100);k.close()
 def test_generation_and_scope_are_sticky(self):
  j=p.Journal(self.folder,self.signature,'production');j.close()
  with self.assertRaises(ValueError):p.Journal(self.root/'production/new',self.signature,'production')
  with self.assertRaises(ValueError):p.Journal(self.folder,dict(self.signature,extra='changed'),'production')
  with self.assertRaises(ValueError):p.Journal(self.folder,self.signature,'pilot')
 def test_bad_roster_rejected(self):
  with self.assertRaises(ValueError):p.Journal(self.folder,dict(self.signature,roster=['VOL']),'production')
  j=c.CohortJournal(self.folder,self.signature,'production')
  try:
   with self.assertRaises(ValueError):j.record_arm({}, {'cohort_id':'five','roster':['VOL']})
  finally:j.close()
 def test_symlink_folder_rejected(self):
  (self.root/'production').mkdir(mode=0o700);(self.root/'target').mkdir();self.folder.symlink_to(self.root/'target',target_is_directory=True)
  with self.assertRaises(ValueError):p.Journal(self.folder,self.signature,'production')
 def test_actual_process_interruption(self):
  child=subprocess.Popen([sys.executable,'-I','-B',str(Path(__file__).resolve()),'--fixture-child',str(self.root)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  try:
   self.assertTrue(select.select([child.stdout],[],[],10)[0],'synthetic child did not become ready')
   self.assertEqual(child.stdout.readline().strip(),'SYNTHETIC_READY')
   child.terminate();self.assertEqual(child.wait(timeout=10),-signal.SIGTERM)
  finally:
   if child.poll() is None:child.kill();child.wait(timeout=10)
   child.stdout.close();child.stderr.close()
  j=p.Journal(self.folder,self.signature,'production')
  try:self.assertEqual(j.last,100);self.assertEqual(j.restored['timestamp_ms'],100)
  finally:j.close()
def child(root):
 root=Path(root).absolute();base=Path(__file__).resolve().parents[1]/'tmp/synthetic'
 if root.parent!=base or root.resolve()!=root:raise ValueError('unsafe synthetic fixture root')
 p.ROOT=root;signature={'schema':'five_production_v1','roster':['VOL','NET','FIX','GATE','REG']};j=p.Journal(root/'production/run',signature,'production');j.start_session();j.record(100,None,None,[],{'timestamp_ms':100,'accounts':{}},True);j.record(200,None,None,[],None,False);print('SYNTHETIC_READY',flush=True)
 while True:signal.pause()
if __name__=='__main__':
 if len(sys.argv)==3 and sys.argv[1]=='--fixture-child':child(sys.argv[2])
 else:unittest.main()
