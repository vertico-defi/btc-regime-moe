import subprocess,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
class InspectCLI(unittest.TestCase):
 def call(self,*args):return subprocess.run(['bash',str(ROOT/'phase5b_runner/launch.sh'),'inspect',*args],cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
 def test_reserved_is_rejected_before_resource_access(self):
  p=self.call('--fold','3','--bank-seed','42','--policy','K6','--timestamp','2026-01-01T00:00:00Z')
  self.assertNotEqual(p.returncode,0);self.assertIn('reserved 2026 timestamp is forbidden',p.stderr);self.assertNotIn('resource guard',p.stderr)
 def test_invalid_scope_rejected_before_resource_access(self):
  p=self.call('--fold','2','--bank-seed','42','--policy','ACT6','--scope','pilot')
  self.assertNotEqual(p.returncode,0);self.assertIn('pilot scope is fold 1',p.stderr)
 def test_help(self):
  p=self.call('--help');self.assertEqual(p.returncode,0);self.assertIn('--policy',p.stdout)
if __name__=='__main__':unittest.main()
