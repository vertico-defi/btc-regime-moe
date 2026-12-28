"""Synthetic systemd writer, lease and actual worker loop in separate processes."""
import json,selectors,sqlite3,subprocess,sys,time,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import test_lifecycle_bootstrap as bootstrap_fixture
from systemd_service_fixture import FixtureService
from cooperative_lease_fixture import Lease
HERE=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 def test_restart_wins_race_so_worker_cannot_open_session(self):
  root,digest=bootstrap_fixture.Tests().prepare();service=FixtureService();events=root/'writer_events.jsonl'
  try:
   p=subprocess.run(['systemd-run','--user','--quiet','--unit',service.unit,'--description',service.description,'--property=Restart=no','--property=Nice=15','--property=IOSchedulingClass=idle','--property=RuntimeMaxSec=60',sys.executable,'-I','-B',str(HERE/'synthetic_lock_writer.py'),str(root)],capture_output=True,text=True,timeout=10)
   if p.returncode:raise RuntimeError('synthetic writer launch failed: '+p.stderr[-300:])
   service.created=True
   for _ in range(100):
    rows=[json.loads(line) for line in events.read_text().splitlines()] if events.exists() else []
    if rows:break
    time.sleep(.05)
   self.assertEqual(rows[-1]['status'],'acquired');self.assertEqual(service.inspect()['ActiveState'],'active')
   child=subprocess.run([sys.executable,'-I','-B',str(HERE/'lifecycle_fixture_runner.py'),str(root),digest,'normal'],capture_output=True,text=True,timeout=10)
   self.assertNotEqual(child.returncode,0);self.assertIn('BlockingIOError',child.stderr);self.assertFalse((root/'production/run/panel.json').exists())
   db=sqlite3.connect(root/'production/run/paper.sqlite3')
   try:self.assertEqual(db.execute('SELECT count(*) FROM sessions').fetchone()[0],0)
   finally:db.close()
   self.assertEqual(service.inspect()['ActiveState'],'active')
  finally:
   if service.created:service.stop()
 def test_stopped_fixture_to_worker_lease_excludes_restart(self):
  root,digest=bootstrap_fixture.Tests().prepare();events=root/'writer_events.jsonl';services=[];child=None
  def launch_writer():
   service=FixtureService();services.append(service);p=subprocess.run(['systemd-run','--user','--quiet','--unit',service.unit,'--description',service.description,'--property=Restart=no','--property=Nice=15','--property=IOSchedulingClass=idle','--property=RuntimeMaxSec=60',sys.executable,'-I','-B',str(HERE/'synthetic_lock_writer.py'),str(root)],capture_output=True,text=True,timeout=10)
   if p.returncode:raise RuntimeError('synthetic writer launch failed: '+p.stderr[-300:])
   service.created=True;return service
  def wait_status(n):
   for _ in range(100):
    rows=[json.loads(line) for line in events.read_text().splitlines()] if events.exists() else []
    if len(rows)>=n:return rows[-1]['status']
    time.sleep(.05)
   raise TimeoutError('synthetic writer event missing')
  try:
   old=launch_writer();self.assertEqual(wait_status(1),'acquired')
   with self.assertRaises(BlockingIOError):Lease(root/'writer.lock',lambda:True,lambda:{'service_state':'inactive','monitor_count':0})
   old.stop();self.assertEqual(wait_status(2),'stopped')
   child=subprocess.Popen([sys.executable,'-I','-B',str(HERE/'lifecycle_fixture_runner.py'),str(root),digest,'hold'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
   selector=selectors.DefaultSelector();selector.register(child.stdout,selectors.EVENT_READ)
   try:
    if not selector.select(10):raise TimeoutError('synthetic worker heartbeat missing')
    ready=json.loads(child.stdout.readline());self.assertEqual(ready['status'],'synthetic_heartbeat_ready');self.assertEqual(ready['pid'],child.pid)
   finally:selector.close()
   blocked=launch_writer();self.assertEqual(wait_status(3),'blocked')
   for _ in range(100):
    state=blocked.inspect()
    if state.get('ActiveState')=='failed':break
    time.sleep(.05)
   self.assertEqual(state.get('ActiveState'),'failed');blocked.command('reset-failed',blocked.unit);blocked.created=False
   child.stdin.write('\n');child.stdin.flush();out,err=child.communicate(timeout=10);self.assertEqual(child.returncode,0,err);self.assertEqual(json.loads(out.splitlines()[-1])['status'],'active_paper_clean_drain')
  finally:
   if child is not None and child.poll() is None:child.terminate();child.wait(timeout=5)
   for service in services:
    if service.created:
     try:
      state=service.inspect()
      if state.get('ActiveState')=='failed':service.command('reset-failed',service.unit);service.created=False
      else:service.stop()
     except (ValueError,RuntimeError):pass
if __name__=='__main__':unittest.main()
