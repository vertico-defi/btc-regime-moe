"""Test successor CLI dispatch in a disconnected temporary filesystem."""
import os,shutil,subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class LauncherTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)/'run';(self.root/'phase5a_runner').mkdir(parents=True);self.launch=self.root/'phase5a_runner/launch.sh';shutil.copyfile(HERE/'launcher_candidate.sh',self.launch)
  self.home=Path(self.tmp.name)/'home';python=self.home/'TradingUni/experiments/macrohft_benchmark/.venv311/bin/python';python.parent.mkdir(parents=True);self.log=Path(self.tmp.name)/'calls';python.write_text('#!/bin/bash\nprintf "%s\\n" "$*" >> "$TEST_LOG"\n');python.chmod(0o700)
  inspect=self.root/'inspection/inspect.sh';inspect.parent.mkdir(parents=True);inspect.write_text('#!/bin/bash\nprintf "inspect:%s\\n" "$*" >> "$TEST_LOG"\n');inspect.chmod(0o700)
  self.env=dict(os.environ,HOME=str(self.home),TEST_LOG=str(self.log))
 def tearDown(self):self.tmp.cleanup()
 def call(self,*args):return subprocess.run(['bash',str(self.launch),*args],env=self.env,capture_output=True,text=True)
 def test_inspect(self):
  p=self.call('inspect','--fold','1','--last','10');self.assertEqual(p.returncode,0);calls=self.log.read_text().splitlines();self.assertIn('bootstrap5a.py',calls[0]);self.assertEqual(calls[1],'inspect:--fold 1 --last 10')
 def test_verify_resume_publication(self):
  for cmd in ('verify','resume','publish-only'):
   p=self.call(cmd);self.assertEqual(p.returncode,0);calls=self.log.read_text().splitlines();self.assertTrue(calls[-1].endswith('verify_guard5a.py '+cmd))
 def test_status(self):
  self.assertEqual(self.call('status').returncode,0);self.assertTrue(self.log.read_text().splitlines()[-1].endswith('supervisor5a.py status'))
 def test_unexpected_and_extra(self):
  self.assertEqual(self.call('nope').returncode,2);self.assertEqual(self.call('verify','extra').returncode,2)
if __name__=='__main__':unittest.main()
