import os,subprocess,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import publish5b as p
class Publication(unittest.TestCase):
 def test_redaction_and_sensitive_key_rejection(self):
  b=p.safe_text((str(Path.home())+'/TradingUni/private').encode(),Path('/tmp/run'));self.assertNotIn(str(Path.home()).encode(),b)
  with self.assertRaises(ValueError):p.assert_aggregate({'rows':[{'timestamp':42}]})
  p.assert_aggregate({'fold':1,'fills':23,'return_mean':.1})
 def test_local_git_blob_verification(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);env=dict(os.environ,GIT_CONFIG_GLOBAL='/dev/null',GIT_CONFIG_NOSYSTEM='1');subprocess.run(['git','init','-q',str(root)],check=True,env=env)
   (root/'file.txt').write_bytes(b'sanitized data\n')
   for args in (('add','file.txt'),('-c','user.name=Fixture','-c','user.email=fixture@example.invalid','-c','core.hooksPath=/dev/null','commit','-qm','fixture')):subprocess.run(['git',*args],cwd=root,env=env,check=True)
   p.verify_bytes(root,'HEAD',{'file.txt':b'sanitized data\n'},'')
   with self.assertRaisesRegex(ValueError,'blob differs'):p.verify_bytes(root,'HEAD',{'file.txt':b'changed\n'},'')
 def test_private_run_identity_rejects_fixture(self):
  with tempfile.TemporaryDirectory() as td:
   with self.assertRaises(ValueError):p._dest(Path(td).resolve())
if __name__=='__main__':unittest.main()
