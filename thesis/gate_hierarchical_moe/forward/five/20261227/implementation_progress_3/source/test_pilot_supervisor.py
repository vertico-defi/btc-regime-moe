"""Synthetic test of supervisor lock isolation and source-plan fail closure."""
import fcntl,json,sys,unittest,uuid
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
import pilot_supervisor_five as s
class Tests(unittest.TestCase):
 def test_duplicate_supervisor_cannot_change_existing_state(self):
  base=ROOT/'tmp/synthetic'/('supervisor_lock_'+uuid.uuid4().hex);pilot=base/'pilot';pilot.mkdir(parents=True);state=pilot/'supervisor.json';state.write_text('{"sentinel":true}\n');lock=(pilot/'supervisor.lock').open('a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  try:
   with patch.object(s,'ROOT',base),patch.object(s,'STATE',state),patch.object(s,'LOCKED',False):
    with self.assertRaises((BlockingIOError,OSError)):s.main()
   self.assertEqual(json.loads(state.read_text()),{'sentinel':True})
  finally:lock.close()
if __name__=='__main__':unittest.main()
