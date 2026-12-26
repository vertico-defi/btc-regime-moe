import subprocess,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import publish_workflow_ref as publish
class PublicationTest(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.p=Path(self.t.name);self.bare=self.p/'remote.git';self.work=self.p/'checkout';self.run_git(self.p,'init','--bare','--initial-branch=main',str(self.bare));self.run_git(self.p,'clone',str(self.bare),str(self.work));self.run_git(self.work,'config','user.name','Fixture');self.run_git(self.work,'config','user.email','fixture@example.invalid');(self.work/'base.txt').write_text('base\n');self.run_git(self.work,'add','base.txt');self.run_git(self.work,'commit','-m','base');self.run_git(self.work,'push','origin','HEAD:refs/heads/main');(self.work/'result.txt').write_text('safe aggregate\n');self.mock=patch.object(publish,'remote_ok',return_value=True);self.mock.start()
 def tearDown(self):self.mock.stop();self.t.cleanup()
 def run_git(self,where,*args):return subprocess.run(['git',*args],cwd=where,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True).stdout.strip()
 def call(self,paths=('result.txt',),dry=False):return publish.publish(self.work,paths,'fixture milestone',dry)
 def test_non_git_experiment_tree(self):
  with self.assertRaises(RuntimeError):publish.publish(self.p,('result.txt',),'x',True)
 def test_unborn_head(self):
  q=self.p/'unborn';q.mkdir();self.run_git(q,'init')
  with self.assertRaises(RuntimeError):publish.publish(q,('x',),'x',True)
 def test_missing_upstream_branch(self):
  self.run_git(self.bare,'update-ref','-d','refs/heads/main')
  with self.assertRaises(ValueError):self.call(dry=True)
 def test_ignored_file_rejected(self):
  (self.work/'.gitignore').write_text('result.txt\n')
  with self.assertRaises(ValueError):self.call(dry=True)
 def test_unrelated_staged_changes_rejected(self):
  (self.work/'other.txt').write_text('other');self.run_git(self.work,'add','other.txt')
  with self.assertRaises(ValueError):self.call(dry=True)
 def test_rejected_push_then_retry(self):
  original=publish.git
  def fail(root,*args,**kw):
   if args[0]=='push':raise RuntimeError('simulated rejected push')
   return original(root,*args,**kw)
  with patch.object(publish,'git',side_effect=fail):
   with self.assertRaises(RuntimeError):self.call()
  self.assertEqual(self.call()['status'],'published')
 def test_success_and_repeat(self):
  self.assertEqual(self.call(dry=True)['status'],'dry_run');r=self.call();self.assertEqual(r['status'],'published');self.assertEqual(r['commit'],r['remote']);self.assertEqual(self.call()['status'],'unchanged')
if __name__=='__main__':unittest.main()
