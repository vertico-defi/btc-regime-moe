"""Synthetic source-bound standby plan checks; no live service or feed."""
import fcntl,json,shutil,sys,unittest,uuid
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
import standby_entry as entry
import standby_supervisor as sup
class Tests(unittest.TestCase):
 def setUp(self):
  self.root=ROOT/'tmp/synthetic'/('standby_plan_'+uuid.uuid4().hex);self.src=self.root/'src';self.src.mkdir(parents=True);self.base=self.root/'production';self.base.mkdir(mode=0o700);self.pilot=self.root/'pilot/fixture';self.pilot.mkdir(parents=True);(self.root/'SYNTHETIC_ONLY.txt').write_text('Synthetic plan fixture, never a live approval.\n');(self.pilot/'PILOT_RECOVERY_INDEPENDENT.json').write_text('{}');(self.root/'pilot/supervisor.json').write_text(json.dumps({'folder':str(self.pilot)}))
  for name in entry.SOURCES:shutil.copyfile(HERE/name,self.src/name)
  self.current={'status':'pilot_preflight_pass_pending_independent_review','drain_bytes':1,'synthetic_own_operating_allowance_bytes':2,'unexplained_24h_allowance_bytes':3,'legacy_24h_allowance_bytes':4};self.patches=[patch.object(sup,'ROOT',self.root),patch.object(sup,'BASE',self.base),patch.object(sup,'HERE',self.src),patch.object(entry,'ROOT',self.root),patch.object(entry,'HERE',self.src),patch.object(sup.readiness,'inspect',return_value={'status':'standby_prerequisites_pass_only','reasons':{}}),patch.object(sup,'evaluate',return_value=self.current),patch.object(entry,'evaluate',return_value=self.current)]
  for p in self.patches:p.start()
 def tearDown(self):
  for p in reversed(self.patches):p.stop()
 def test_plan_binding_and_no_overwrite(self):
  folder=self.base/'standby_fixture';plan=sup.make_plan(folder);self.assertEqual(plan['drain_bytes'],10);self.assertEqual(entry.check_plan(folder)['status'],'data_only_standby_plan')
  with self.assertRaises(ValueError):sup.make_plan(folder)
  (self.src/'standby_worker.py').write_text('tampered\n')
  with self.assertRaises(ValueError):entry.check_plan(folder)
 def test_partial_plan_folder_can_resume(self):
  folder=self.base/'standby_fixture';folder.mkdir(mode=0o700);(folder/'orphan.tmp').write_text('partial synthetic write')
  self.assertEqual(sup.make_plan(folder)['status'],'data_only_standby_plan')
 def test_existing_supervisor_lock_prevents_duplicate(self):
  lock=(self.base/'standby_supervisor.lock').open('a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  try:
   with patch.object(sup,'STATE',self.base/'standby_supervisor.json'),patch.object(sup,'PY',Path(sys.executable)):
    with self.assertRaises((BlockingIOError,OSError)):sup.main()
   self.assertFalse((self.base/'standby_supervisor.json').exists())
  finally:lock.close()
 def test_pending_pilot_never_launches_worker(self):
  class Probe:
   def __init__(self,*args):pass
   def read(self):return {'alerts':[],'warnings':[]}
  with patch.object(sup,'STATE',self.base/'standby_supervisor.json'),patch.object(sup,'PY',Path(sys.executable)),patch.object(sup,'ClockProbe',Probe),patch.object(sup.signal,'signal'),patch.object(sup.readiness,'inspect',return_value={'status':'standby_not_ready','checks':{'pilot':False}}),patch.object(sup.time,'sleep',side_effect=RuntimeError('synthetic stop')),patch.object(sup.subprocess,'Popen',side_effect=AssertionError('must not launch')):
   with self.assertRaisesRegex(RuntimeError,'synthetic stop'):sup.main()
  state=json.loads((self.base/'standby_supervisor.json').read_text());self.assertEqual(state['status'],'waiting_for_verified_standby_prerequisites');self.assertIsNone(state['worker_pid'])
if __name__=='__main__':unittest.main()
