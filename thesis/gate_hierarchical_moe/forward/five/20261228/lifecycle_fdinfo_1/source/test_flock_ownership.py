"""Check real kernel lock state without acquiring a live-service lock."""
import fcntl,os,sys,unittest,uuid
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

if __name__=='__main__':unittest.main()
