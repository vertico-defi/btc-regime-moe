import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import production_supervisor as s

class ProductionSupervisorTest(unittest.TestCase):
 def test_identity_uses_birth_time_and_rejects_zombie(self):
  with patch.object(s.guard4b,'identity',return_value={'ticks':19,'state':'S'}):
   self.assertTrue(s.alive(101,19));self.assertFalse(s.alive(101,18));self.assertFalse(s.alive(None,19))
  with patch.object(s.guard4b,'identity',return_value={'ticks':19,'state':'Z'}):self.assertFalse(s.alive(101,19))
 def test_missing_process_is_not_adopted(self):
  with patch.object(s.guard4b,'identity',return_value=None):self.assertFalse(s.alive(101,19))
 def test_adoption_checks_birth_and_exact_command(self):
  folder=Path('/example/cohort');args=[str(s.PY),'-I','-B',str(s.HERE/'production_entry.py'),'run','--folder',str(folder)];raw=('\0'.join(args)+'\0').encode()
  with patch.object(s,'alive',return_value=True),patch.object(Path,'read_bytes',return_value=raw):self.assertTrue(s.owned_child(101,19,folder));self.assertFalse(s.owned_child(101,19,Path('/other')))
  with patch.object(s,'alive',return_value=False):self.assertFalse(s.owned_child(101,19,folder))
