"""Exercise the shared read-only identity observer on a real fixture unit."""
import json,subprocess,sys,time,unittest,uuid
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import service_identity as identity
from systemd_service_fixture import FixtureService
from ownership_lock_fixture import ROOT
HERE=Path(__file__).resolve().parent

class Tests(unittest.TestCase):
 def test_real_fixture_writer_identity_lock_and_races(self):
  folder=ROOT/'tmp/synthetic'/('identity_'+uuid.uuid4().hex);folder.mkdir(mode=0o700,parents=True)
  lock=folder/'writer.lock';lock.write_text('synthetic only\n');events=folder/'writer_events.jsonl';service=FixtureService()
  try:
   p=subprocess.run(['systemd-run','--user','--quiet','--unit',service.unit,'--description',service.description,'--property=Restart=no','--property=Nice=15','--property=IOSchedulingClass=idle','--property=RuntimeMaxSec=60','--working-directory='+str(folder),sys.executable,'-I','-B',str(HERE/'synthetic_lock_writer.py'),str(folder)],capture_output=True,text=True,timeout=10)
   if p.returncode:raise RuntimeError('fixture service launch failed: '+p.stderr[-300:])
   service.created=True
   for _ in range(100):
    rows=[json.loads(line) for line in events.read_text().splitlines()] if events.exists() else []
    if rows:break
    time.sleep(.05)
   self.assertEqual(rows[-1]['status'],'acquired')
   args=(str(HERE/'synthetic_lock_writer.py'),str(folder))
   result=identity.observe(service.unit,folder,args,lock)
   self.assertEqual(result['pid'],rows[-1]['pid']);self.assertTrue(result['lock_owner_verified'])
   with self.assertRaisesRegex(ValueError,'process identity'):identity.observe(service.unit,folder,('not-the-writer',),lock)
   other=folder/'unheld.lock';other.write_text('synthetic only\n')
   with self.assertRaisesRegex(ValueError,'writer lock'):identity.observe(service.unit,folder,args,other)
   real=identity.unit_state;calls=[]
   def changed(unit):
    data=real(unit);calls.append(True)
    if len(calls)>1:data['ExecMainStartTimestampMonotonic']='0'
    return data
   with patch.object(identity,'unit_state',side_effect=changed):
    with self.assertRaisesRegex(ValueError,'changed during observation'):identity.observe(service.unit,folder,args,lock)
   service.stop()
   with self.assertRaises((ValueError,RuntimeError)):identity.observe(service.unit,folder,args,lock)
  finally:
   if service.created:service.stop()

if __name__=='__main__':unittest.main()
