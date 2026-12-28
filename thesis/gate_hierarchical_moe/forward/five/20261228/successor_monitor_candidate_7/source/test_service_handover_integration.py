"""Synthetic handover using a real, uniquely named transient systemd unit."""
import subprocess,sys,unittest,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from systemd_service_fixture import FixtureService
from handover_controller_fixture import FixtureController
from ownership_lock_fixture import FixtureLock,ROOT
from cooperative_lease_fixture import Lease
from test_handover_controller_fixture import Backend
class Tests(unittest.TestCase):
 def exercise(self,fail):
  folder=ROOT/'tmp/synthetic'/('service_handover_'+uuid.uuid4().hex);folder.mkdir(mode=0o700,parents=True);lockpath=folder/'writer.lock';lockpath.write_text('synthetic only\n');service=FixtureService();service.create()
  def actual_state():
   p=subprocess.run(['systemctl','--user','show',service.unit,'-p','LoadState','-p','ActiveState','-p','MainPID'],capture_output=True,text=True,timeout=5);d=dict(x.split('=',1) for x in p.stdout.splitlines() if '=' in x)
   if d.get('LoadState')=='not-found' or d.get('ActiveState')=='inactive':return {'service_state':'inactive','monitor_count':0}
   if d.get('ActiveState')=='active' and int(d.get('MainPID','0'))>0:return {'service_state':'active','monitor_count':1}
   raise ValueError('synthetic unit state unconfirmed')
  class RealFixtureBackend(Backend):
   def __init__(self):super().__init__(fail=fail);self.legacy=FixtureLock(lockpath);self.successor=None
   def graceful_stop(self):
    service.stop();self.legacy.close();self.legacy=None
    if actual_state()['service_state']!='inactive':raise AssertionError('synthetic unit did not stop')
    super().graceful_stop()
   def verify_final(self):self.successor=Lease(lockpath,lambda:True,actual_state);super().verify_final()
   def enroll(self):
    if self.successor is None or not self.successor.assert_owner() or actual_state()['service_state']!='inactive':raise AssertionError('synthetic ownership not exclusive')
    super().enroll()
   def rollback(self):
    self.successor.close();self.successor=None;self.legacy=FixtureLock(lockpath);service.create();super().rollback()
  backend=RealFixtureBackend();controller=None
  try:
   controller=FixtureController(folder,backend)
   for _ in range(10):
    outcome=controller.step()
    if outcome['state']=='active' or backend.rollbacks:break
   if fail:
    self.assertEqual((backend.enrolls,backend.rollbacks),(0,1));self.assertEqual(actual_state()['service_state'],'active');self.assertTrue(backend.legacy.intact())
   else:
    self.assertEqual((backend.enrolls,backend.rollbacks),(1,0));self.assertEqual(actual_state()['service_state'],'inactive');self.assertTrue(backend.successor.assert_owner())
    with self.assertRaises(BlockingIOError):FixtureLock(lockpath)
  finally:
   if controller is not None:controller.close()
   if backend.successor:backend.successor.close()
   if backend.legacy:backend.legacy.close()
   if service.created:service.stop()
 def test_actual_fixture_service_successful_handover(self):self.exercise(False)
 def test_actual_fixture_service_failed_check_rollback(self):self.exercise(True)
if __name__=='__main__':unittest.main()
