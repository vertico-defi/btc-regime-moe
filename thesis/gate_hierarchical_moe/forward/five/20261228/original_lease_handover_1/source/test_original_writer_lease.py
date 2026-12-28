"""Synthetic race and authorization checks for the original-writer lease."""
import fcntl,sys,unittest,uuid
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import original_writer_lease as candidate
from ownership_lock_fixture import FixtureLock
ROOT=HERE.parent/'tmp/synthetic'
class Tests(unittest.TestCase):
 def path(self):
  p=ROOT/('original_lease_'+uuid.uuid4().hex);p.mkdir(mode=0o700,parents=True);lock=p/'writer.lock';lock.write_text('synthetic only\n');return lock
 def test_competing_writer_is_excluded(self):
  path=self.path();old=FixtureLock(path)
  try:
   with self.assertRaises(BlockingIOError):candidate.OriginalWriterLease(path,lambda:True,lambda lease:True)
  finally:old.close()
  lease=candidate.OriginalWriterLease(path,lambda:True,lambda held:held.assert_owner())
  try:
   self.assertTrue(lease.assert_owner())
   with self.assertRaises(BlockingIOError):FixtureLock(path)
   fcntl.flock(lease.file.fileno(),fcntl.LOCK_UN);self.assertFalse(lease.assert_owner())
  finally:lease.close()
 def test_changed_authority_or_active_service_releases_lock(self):
  path=self.path()
  with self.assertRaisesRegex(ValueError,'changed during acquisition'):candidate.OriginalWriterLease(path,lambda:True,lambda lease:False)
  probe=FixtureLock(path);probe.close()
  with self.assertRaisesRegex(ValueError,'before lease'):candidate.OriginalWriterLease(path,lambda:False,lambda lease:True)
 def test_original_entry_checks_authorization_and_service_before_open(self):
  with self.assertRaisesRegex(ValueError,'authorization check required'):candidate.acquire_original(None)
  with patch.object(candidate.service_identity,'unit_state',return_value={'ActiveState':'active'}),patch.object(candidate.service_identity,'check_inactive',side_effect=ValueError('active service')):
   with self.assertRaisesRegex(ValueError,'active service'):candidate.acquire_original(lambda:True)
if __name__=='__main__':unittest.main()
