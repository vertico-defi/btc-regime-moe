"""Check real kernel lock state without acquiring a live-service lock."""
import fcntl,os,subprocess,sys,unittest,uuid
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
from flock_ownership import held
from ownership_lock_fixture import FixtureLock,ROOT

class Tests(unittest.TestCase):
 def setUp(self):
  self.folder=ROOT/'tmp/synthetic'/('fdinfo_lock_'+uuid.uuid4().hex)
  self.folder.mkdir(mode=0o700,parents=True)
  self.path=self.folder/'writer.lock';self.path.write_text('synthetic only\n')
  self.lock=FixtureLock(self.path)
 def tearDown(self):self.lock.close()
 def check(self):return held(self.path,self.lock.file,self.lock.identity,os.getpid())
 def test_locked_then_explicitly_unlocked(self):
  self.assertTrue(self.check())
  fcntl.flock(self.lock.file,fcntl.LOCK_UN)
  self.assertFalse(self.check())
  # Verification must not reacquire the lock as a side effect.
  other=self.path.open('r')
  try:fcntl.flock(other,fcntl.LOCK_EX|fcntl.LOCK_NB)
  finally:other.close()
  self.assertFalse(self.check())
 def test_wrong_inode_or_process_rejected(self):
  dev,ino=self.lock.identity
  self.assertFalse(held(self.path,self.lock.file,(dev,ino+1),os.getpid()))
  self.assertFalse(held(self.path,self.lock.file,self.lock.identity,os.getpid()+1))
 def test_missing_or_malformed_kernel_evidence_rejected(self):
  with patch.object(Path,'read_text',side_effect=OSError('unavailable')):self.assertFalse(self.check())
  with patch.object(Path,'read_text',return_value='lock: malformed\n'):self.assertFalse(self.check())
  with patch.object(Path,'read_text',return_value='lock: 1: POSIX ADVISORY WRITE 1 00:00:1 0 EOF\n'):self.assertFalse(self.check())
 def test_inherited_descriptor_does_not_claim_parent_ownership(self):
  fd=self.lock.file.fileno();dev,ino=self.lock.identity
  code='import os,sys;sys.path.insert(0,sys.argv[1]);from flock_ownership import held;f=os.fdopen(int(sys.argv[3]),"r");sys.exit(1 if held(sys.argv[2],f,(int(sys.argv[4]),int(sys.argv[5])),os.getpid()) else 0)'
  result=subprocess.run([sys.executable,'-I','-B','-c',code,str(Path(__file__).resolve().parent),str(self.path),str(fd),str(dev),str(ino)],pass_fds=(fd,),capture_output=True,text=True,timeout=10)
  self.assertEqual(result.returncode,0,result.stderr)
  self.assertTrue(self.check())

if __name__=='__main__':unittest.main()
