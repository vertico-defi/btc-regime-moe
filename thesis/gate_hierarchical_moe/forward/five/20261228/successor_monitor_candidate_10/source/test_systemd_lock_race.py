"""Real transient synthetic writers competing for a synthetic lock inode."""
import json,subprocess,sys,time,unittest,uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from systemd_service_fixture import FixtureService
from cooperative_lease_fixture import Lease,ROOT
HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 def test_writer_and_successor_race_without_overlapping_lock_owners(self):
  folder=ROOT/'tmp/synthetic'/('systemd_lock_'+uuid.uuid4().hex);folder.mkdir(mode=0o700,parents=True);(folder/'writer.lock').write_text('synthetic only\n');events=folder/'writer_events.jsonl';services=[];lease=None
  def launch():
   service=FixtureService();services.append(service);p=subprocess.run(['systemd-run','--user','--quiet','--unit',service.unit,'--description',service.description,'--property=Restart=no','--property=Nice=15','--property=IOSchedulingClass=idle','--property=RuntimeMaxSec=60',sys.executable,'-I','-B',str(HERE/'synthetic_lock_writer.py'),str(folder)],capture_output=True,text=True,timeout=10)
   if p.returncode:raise RuntimeError('synthetic writer launch failed: '+p.stderr[-300:])
   service.created=True;return service
  def wait_status(n):
   for _ in range(100):
    rows=[json.loads(line) for line in events.read_text().splitlines()] if events.exists() else []
    if len(rows)>=n:return rows[-1]['status']
    time.sleep(.05)
   raise TimeoutError('synthetic writer event missing')
  try:
   old=launch();self.assertEqual(wait_status(1),'acquired')
   with self.assertRaises(BlockingIOError):Lease(folder/'writer.lock',lambda:True,lambda:{'service_state':'inactive','monitor_count':0})
   old.stop();self.assertEqual(wait_status(2),'stopped');lease=Lease(folder/'writer.lock',lambda:True,lambda:{'service_state':'inactive','monitor_count':0});self.assertTrue(lease.assert_owner())
   blocked=launch();self.assertEqual(wait_status(3),'blocked');self.assertTrue(lease.assert_owner())
   for _ in range(100):
    state=blocked.inspect()
    if state.get('ActiveState')=='failed':break
    time.sleep(.05)
   self.assertEqual(state.get('ActiveState'),'failed');blocked.command('reset-failed',blocked.unit);blocked.created=False
   lease.close();lease=None;again=launch();self.assertEqual(wait_status(4),'acquired');again.stop();self.assertEqual(wait_status(5),'stopped')
  finally:
   if lease:lease.close()
   for service in services:
    if service.created:
     try:
      state=service.inspect()
      if state.get('ActiveState')=='failed':service.command('reset-failed',service.unit);service.created=False
      else:service.stop()
     except (ValueError,RuntimeError):pass
if __name__=='__main__':unittest.main()
