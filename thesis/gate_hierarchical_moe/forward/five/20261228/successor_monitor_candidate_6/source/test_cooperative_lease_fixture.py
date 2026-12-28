"""Synthetic competing legacy/successor lock race and post-check tests."""
import fcntl,sys,unittest,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from cooperative_lease_fixture import Lease,ROOT
from ownership_lock_fixture import FixtureLock
class Tests(unittest.TestCase):
 def path(self):
  folder=ROOT/'tmp/synthetic'/('lease_'+uuid.uuid4().hex);folder.mkdir(parents=True);p=folder/'writer.lock';p.write_text('synthetic only\n');return p
 def test_legacy_wins_race_so_successor_fails_closed(self):
  p=self.path();old=FixtureLock(p)
  try:
   with self.assertRaises(BlockingIOError):Lease(p,lambda:True,lambda:{'service_state':'inactive','monitor_count':0})
  finally:old.close()
 def test_successor_wins_race_so_legacy_cannot_acquire(self):
  p=self.path();lease=Lease(p,lambda:True,lambda:{'service_state':'inactive','monitor_count':0})
  try:
   self.assertTrue(lease.assert_owner())
   with self.assertRaises(BlockingIOError):FixtureLock(p)
   fcntl.flock(lease.file.fileno(),fcntl.LOCK_UN);self.assertFalse(lease.assert_owner())
  finally:lease.close()
 def test_service_restart_during_acquisition_releases_lease(self):
  p=self.path();states=iter(({'service_state':'inactive','monitor_count':0},{'service_state':'active','monitor_count':1}))
  with self.assertRaisesRegex(ValueError,'changed during'):Lease(p,lambda:True,lambda:next(states))
  old=FixtureLock(p);old.close()
 def test_unverified_retirement_and_external_path_fail(self):
  p=self.path()
  with self.assertRaises(ValueError):Lease(p,lambda:False,lambda:{'service_state':'inactive','monitor_count':0})
  with self.assertRaises(ValueError):Lease('/tmp/writer.lock',lambda:True,lambda:{'service_state':'inactive','monitor_count':0})
if __name__=='__main__':unittest.main()
