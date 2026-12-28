"""Synthetic cross-process writer exclusion and lock-identity checks."""
import subprocess,sys,unittest,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ownership_lock_fixture import FixtureLock,ROOT
class Tests(unittest.TestCase):
 def path(self):
  folder=ROOT/'tmp/synthetic'/('ownership_'+uuid.uuid4().hex);folder.mkdir(parents=True);p=folder/'writer.lock';p.write_text('synthetic only\n');return p
 def test_exclusion_and_release_across_processes(self):
  p=self.path();code="import fcntl,os,sys;f=os.open(sys.argv[1],os.O_RDONLY);fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);print('locked',flush=True);sys.stdin.readline()"
  child=subprocess.Popen([sys.executable,'-I','-B','-c',code,str(p)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  try:
   self.assertEqual(child.stdout.readline().strip(),'locked')
   with self.assertRaises(BlockingIOError):FixtureLock(p)
   child.stdin.write('\n');child.stdin.flush();self.assertEqual(child.wait(timeout=5),0)
   hold=FixtureLock(p)
   try:self.assertTrue(hold.intact())
   finally:hold.close()
  finally:
   if child.poll() is None:child.terminate();child.wait(timeout=5)
   child.stdin.close();child.stdout.close();child.stderr.close()
 def test_replaced_path_invalidates_held_identity(self):
  p=self.path();hold=FixtureLock(p)
  try:
   p.rename(p.with_name('original_writer.lock'));p.write_text('replacement synthetic file\n');self.assertFalse(hold.intact())
  finally:hold.close()
 def test_abrupt_fixture_exit_releases_lock(self):
  p=self.path();code="import fcntl,os,sys;f=os.open(sys.argv[1],os.O_RDONLY);fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);print('locked',flush=True);sys.stdin.readline();os._exit(7)"
  child=subprocess.Popen([sys.executable,'-I','-B','-c',code,str(p)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  try:
   self.assertEqual(child.stdout.readline().strip(),'locked')
   with self.assertRaises(BlockingIOError):FixtureLock(p)
   child.stdin.write('\n');child.stdin.flush();self.assertEqual(child.wait(timeout=5),7);hold=FixtureLock(p);self.assertTrue(hold.intact());hold.close()
  finally:
   if child.poll() is None:child.terminate();child.wait(timeout=5)
   child.stdin.close();child.stdout.close();child.stderr.close()
 def test_external_path_rejected(self):
  with self.assertRaises(ValueError):FixtureLock('/tmp/writer.lock')
if __name__=='__main__':unittest.main()
