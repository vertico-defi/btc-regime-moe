"""Synthetic crash, retirement and rollback rehearsal, never controls services."""
import sys,unittest,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from handover_decision import FACTS
from handover_journal import ROOT
from handover_controller_fixture import FixtureController
from ownership_lock_fixture import FixtureLock
class Backend:
 synthetic_fixture=True
 def __init__(self,fail=False):
  self.f={k:True for k in FACTS};self.f.update(legacy_inactive=False,successor_enrolled=False,final_checked=False,final_verified=False);self.fail=fail;self.stops=self.enrolls=self.rollbacks=0
 def observe(self):return dict(self.f)
 def graceful_stop(self):
  if self.f['successor_enrolled']:raise AssertionError('unsafe simultaneous ownership')
  self.stops+=1;self.f.update(legacy_active=False,legacy_inactive=True)
 def verify_final(self):self.f.update(final_checked=True,final_verified=not self.fail)
 def enroll(self):
  if self.f['legacy_active'] or not self.f['legacy_inactive'] or not self.f['successor_absent']:raise AssertionError('unsafe enrollment')
  self.enrolls+=1;self.f.update(successor_enrolled=True,successor_absent=False)
 def rollback(self):
  if self.f['successor_enrolled'] or not self.f['successor_absent']:raise AssertionError('unsafe rollback')
  self.rollbacks+=1;self.f.update(legacy_active=True,legacy_inactive=False)
class Tests(unittest.TestCase):
 def folder(self):return ROOT/'tmp/synthetic'/('handover_controller_'+uuid.uuid4().hex)
 def test_restart_after_each_step_reconciles_without_dual_ownership(self):
  folder=self.folder();backend=Backend();actions=[]
  for _ in range(10):
   c=FixtureController(folder,backend);r=c.step();actions.append(r['action']);c.close()
   if r['state']=='active':break
  self.assertEqual((backend.stops,backend.enrolls,backend.rollbacks),(1,1,0));self.assertEqual(actions[-1],'verify_successor');self.assertFalse(backend.f['legacy_active']);self.assertTrue(backend.f['successor_enrolled'])
 def test_failed_final_verification_rolls_back_without_enrollment(self):
  folder=self.folder();backend=Backend(fail=True)
  for _ in range(6):
   c=FixtureController(folder,backend);r=c.step();c.close()
   if backend.rollbacks:break
  self.assertEqual((backend.stops,backend.enrolls,backend.rollbacks),(1,0,1));self.assertTrue(backend.f['legacy_active']);self.assertFalse(backend.f['successor_enrolled'])
 def test_unresolved_publisher_blocks_stop(self):
  backend=Backend();backend.f['publisher_resolved']=False;c=FixtureController(self.folder(),backend)
  try:self.assertEqual(c.step()['action'],'wait');self.assertEqual(backend.stops,0)
  finally:c.close()
 def test_synthetic_successor_lock_excludes_cooperative_restart(self):
  folder=self.folder();folder.mkdir(parents=True);lockpath=folder/'writer.lock';lockpath.write_text('synthetic only\n')
  class LockedBackend(Backend):
   def __init__(self):super().__init__();self.legacy=FixtureLock(lockpath);self.successor=None
   def graceful_stop(self):self.legacy.close();self.legacy=None;super().graceful_stop()
   def verify_final(self):self.successor=FixtureLock(lockpath);super().verify_final()
   def enroll(self):
    if self.successor is None or not self.successor.intact():raise AssertionError('missing successor lock')
    super().enroll()
  backend=LockedBackend();controller=FixtureController(folder,backend)
  try:
   for _ in range(10):
    result=controller.step()
    if result['state']=='active':break
   self.assertEqual(result['state'],'active');self.assertTrue(backend.successor.intact())
   with self.assertRaises(BlockingIOError):FixtureLock(lockpath)
  finally:
   controller.close()
   if backend.legacy:backend.legacy.close()
   if backend.successor:backend.successor.close()
 def test_synthetic_rollback_releases_successor_before_legacy(self):
  folder=self.folder();folder.mkdir(parents=True);lockpath=folder/'writer.lock';lockpath.write_text('synthetic only\n')
  class LockedBackend(Backend):
   def __init__(self):super().__init__(fail=True);self.legacy=FixtureLock(lockpath);self.successor=None
   def graceful_stop(self):self.legacy.close();self.legacy=None;super().graceful_stop()
   def verify_final(self):self.successor=FixtureLock(lockpath);super().verify_final()
   def rollback(self):
    self.successor.close();self.successor=None;self.legacy=FixtureLock(lockpath);super().rollback()
  backend=LockedBackend();controller=FixtureController(folder,backend)
  try:
   for _ in range(6):
    controller.step()
    if backend.rollbacks:break
   self.assertEqual((backend.enrolls,backend.rollbacks),(0,1));self.assertTrue(backend.legacy.intact())
   with self.assertRaises(BlockingIOError):FixtureLock(lockpath)
  finally:
   controller.close()
   if backend.legacy:backend.legacy.close()
   if backend.successor:backend.successor.close()
if __name__=='__main__':unittest.main()
