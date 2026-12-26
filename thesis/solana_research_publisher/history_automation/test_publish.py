import sqlite3,subprocess,unittest
from unittest.mock import patch
from archive import test_collector
from archive import publish

def run(cwd,*args):subprocess.run(args,cwd=cwd,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
class PublishTest(unittest.TestCase):
 def setUp(self):
  self.f=test_collector.CollectorTest('runTest');self.f.setUp();self.f.run_collect();self.root=self.f.root;self.db=self.root/'archive.sqlite';d=sqlite3.connect(self.db);self.f.db.backup(d);d.close()
  self.remote=self.root/'remote.git';run(self.root,'git','init','--bare','--initial-branch=main',str(self.remote));self.repo=self.root/'checkout';run(self.root,'git','clone',str(self.remote),str(self.repo));run(self.repo,'git','config','user.email','archive-test@example.test');run(self.repo,'git','config','user.name','Archive Test');(self.repo/'README.md').write_text('test\n');run(self.repo,'git','add','README.md');run(self.repo,'git','commit','-m','base');run(self.repo,'git','push','-u','origin','main')
 def tearDown(self):self.f.tearDown()
 def call(self):
  with patch('archive.exporter.shutil.disk_usage',return_value=type('Disk',(),{'free':50*1024**3})()):return publish.publish(self.repo,self.db,str(self.remote))
 def test_disk_reserve_guard_before_git(self):
  with patch('archive.publish.shutil.disk_usage',return_value=type('Disk',(),{'free':1})()):
   with self.assertRaisesRegex(RuntimeError,'disk reserve'):publish.publish(self.repo,self.db,str(self.remote))
 def test_noop_after_publication(self):
  self.assertEqual(self.call()['status'],'published');self.assertEqual(self.call()['status'],'unchanged')
 def test_failed_push_retries_committed_work(self):
  original=publish.git;failed=False
  def fake(repo,*args,**kwargs):
   nonlocal failed
   if args[0]=='push' and not failed:failed=True;raise RuntimeError('simulated outage')
   return original(repo,*args,**kwargs)
  with patch('archive.publish.git',side_effect=fake):
   with self.assertRaises(RuntimeError):self.call()
  self.assertEqual(self.call()['status'],'retried');self.assertEqual(self.call()['status'],'unchanged')
 def test_failed_push_rebases_over_unrelated_remote_change(self):
  original=publish.git;failed=False
  def fake(repo,*args,**kwargs):
   nonlocal failed
   if args[0]=='push' and not failed:failed=True;raise RuntimeError('simulated outage')
   return original(repo,*args,**kwargs)
  with patch('archive.publish.git',side_effect=fake):
   with self.assertRaises(RuntimeError):self.call()
  other=self.root/'other';run(self.root,'git','clone',str(self.remote),str(other));run(other,'git','config','user.email','archive-test@example.test');run(other,'git','config','user.name','Archive Test');(other/'unrelated.txt').write_text('preserve');run(other,'git','add','unrelated.txt');run(other,'git','commit','-m','unrelated');run(other,'git','push','origin','main');self.assertEqual(self.call()['status'],'retried');self.assertEqual((self.repo/'unrelated.txt').read_text(),'preserve')
 def test_interrupted_export_is_regenerated(self):
  from archive import exporter
  original=exporter.atomic
  def interrupt(path,data):
   if path.name=='manifest.json':raise OSError('simulated interruption')
   return original(path,data)
  with patch('archive.exporter.atomic',side_effect=interrupt):
   with self.assertRaises(OSError):self.call()
  self.assertEqual(self.call()['status'],'published')
 def test_unrelated_changes_are_preserved(self):
  (self.repo/'unrelated.txt').write_text('preserve')
  with self.assertRaisesRegex(ValueError,'unrelated changes'):self.call()
  self.assertEqual((self.repo/'unrelated.txt').read_text(),'preserve')
if __name__=='__main__':unittest.main()
