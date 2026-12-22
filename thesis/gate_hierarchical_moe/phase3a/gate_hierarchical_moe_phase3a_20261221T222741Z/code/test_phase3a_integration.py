"""Synthetic completion-key and publication-only isolation checks."""
import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import phase3a_run_paths as paths
import phase3a_driver as driver
from routing import ARMS

class KeyIntegrity(unittest.TestCase):
 def test_exact_key_sets_reject_missing_and_extra(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);keys=[(f,s) for f in (1,2,3) for s in (42,43,44)];files=[]
   for f,s in keys:
    files.append(f'data/fold{f}_seed{s}_bank_COMMIT.json')
    files.extend(f'models/fold{f}_seed{s}/{a}/COMMIT.json' for a in ('E1','E2','E3','E4','S'))
    files.extend(f'allocators/fold{f}_seed{s}/{a}/COMMIT.json' for a in ('A','N'))
    files.append(f'allocators/fold{f}_seed{s}/K.json')
    files.extend(f'calibration/fold{f}_seed{s}_{a}.json' for a in ARMS)
    files.extend(f'runs/fold{f}_seed{s}/{a}/COMMIT.json' for a in ARMS)
   for name in files:
    p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.touch()
   with patch.object(paths,'P',root):
    paths.verify_key_sets()
    missing=root/files[0];missing.unlink()
    with self.assertRaisesRegex(ValueError,'missing='):paths.verify_key_sets()
    missing.touch();extra=root/'runs/fold1_seed42/UNEXPECTED/COMMIT.json';extra.parent.mkdir();extra.touch()
    with self.assertRaisesRegex(ValueError,'unexpected='):paths.verify_key_sets()
 def test_publication_retry_never_schedules_science(self):
  with tempfile.TemporaryDirectory() as tmp,patch.object(driver,'P',Path(tmp)),patch.object(driver,'fit',side_effect=AssertionError('fit called')),patch.object(driver.paths,'production',side_effect=AssertionError('replay called')),patch.object(driver,'publish',side_effect=[{'status':'pending'},{'status':'published'}]) as pub:
   first=driver.publish_only();second=driver.publish_only()
   self.assertEqual(first['status'],'pending');self.assertEqual(second['status'],'published')
   self.assertEqual([x.args[0] for x in pub.call_args_list],['verified_progress','verified_progress'])
if __name__=='__main__':unittest.main()
