"""Synthetic checks for synchronized time and wall-clock-step rejection."""
import subprocess,sys,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));sys.path.append(str(ROOT.parent/'gate_moe_forward_expanded/src'))
import clock_guard as c
class Tests(unittest.TestCase):
 def test_unsynchronized_clock_fails_closed(self):
  p=c.ClockProbe(ROOT,ROOT.parent)
  with patch.object(c.guard4b.Probe,'read',return_value={'alerts':[],'warnings':[]}),patch.object(c.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'no\n','')):
   self.assertIn('clock_synchronization_unconfirmed',p.read()['alerts'])
 def test_clock_step_is_detected(self):
  p=c.ClockProbe(ROOT,ROOT.parent)
  with patch.object(c.guard4b.Probe,'read',side_effect=lambda:{'alerts':[],'warnings':[]}),patch.object(c.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'yes\n','')),patch.object(c.time,'monotonic',side_effect=[100.,102.]),patch.object(c.time,'time',side_effect=[1100.,1102.2]):
   self.assertNotIn('system_clock_step',p.read()['alerts']);self.assertIn('system_clock_step',p.read()['alerts'])
if __name__=='__main__':unittest.main()
