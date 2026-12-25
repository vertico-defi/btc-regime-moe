"""Pure supervisor ownership tests; never spawn the production worker."""
import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import worker4b,supervisor4b,guard4b

class Supervisor(unittest.TestCase):
 def test_no_spoofed_guard(self):
  with patch.dict(os.environ,{},clear=True):
   with self.assertRaises(RuntimeError):worker4b.Context()
 def test_missing_handler_fails_before_guard_launch(self):
  # Redirect lookup to an isolated empty test tree; never touch a real run.
  with tempfile.TemporaryDirectory() as t:
   with patch.object(supervisor4b,'HERE',Path(t)):
    for action in ('resume','verify','publish-only','inspect'):
     with self.assertRaisesRegex(RuntimeError,'missing connected'):
      supervisor4b._available(action)
 def test_missing_resource_telemetry_forces_pause(self):
  fake={'warnings':['swap','io_psi'],'alerts':[]}
  with patch.object(guard4b.Probe,'read',return_value=fake),patch.object(supervisor4b,'_budget_valid',return_value=True):
   result=supervisor4b.StrictProbe(Path('/tmp'),Path('/tmp')).read()
  self.assertEqual(result['alerts'],['telemetry_gap_swap','telemetry_gap_io_psi'])
 def test_missing_budget_forces_pause(self):
  with tempfile.TemporaryDirectory() as t:
   result=supervisor4b.StrictProbe(Path(t),Path(t)).read()
   self.assertEqual(result['alerts'],['disk_budget_unverified'])
 def test_git_pending_refuses_scientific_resume(self):
  with tempfile.TemporaryDirectory() as t:
   root=Path(t);(root/'phase4b_status.json').write_text('{"phase":"SCIENCE_COMPLETE_PUBLICATION_PENDING"}')
   with patch.object(supervisor4b,'ROOT',root),patch.object(supervisor4b,'_available') as available:
    with self.assertRaisesRegex(RuntimeError,'publish-only'):supervisor4b.start('resume',[])
    available.assert_not_called()
 def test_signal_requires_owned_process(self):
  # A foreign child identity is refused before killpg can be called.
  class Child:
   pid=55555;birth=12
   def poll(self):return None
  with patch.object(guard4b,'identity',return_value={'parent':1,'ticks':12,'session':55555,'group':55555}),patch.object(guard4b.os,'killpg') as sig:
   with self.assertRaises(RuntimeError):guard4b._signal_owned(Child(),signal_number())
   sig.assert_not_called()
def signal_number():return 19
if __name__=='__main__':unittest.main()
