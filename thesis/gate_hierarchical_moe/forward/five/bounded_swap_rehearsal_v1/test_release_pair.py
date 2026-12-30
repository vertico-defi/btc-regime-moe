from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import release_pair as release

class Selection(unittest.TestCase):
    def test_interrupted_exchange_and_rollback(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td)
            active,stage,alternate=(base/n for n in ('active','stage','alternate'))
            active.mkdir(mode=0o700)
            stage.mkdir(mode=0o700)
            for name in release.FILES:
                (stage/name).write_text('candidate '+name)
                if name in ('cold_start.py','cutover.py','successor.py'):
                    (active/name).write_text('original '+name)
            before,after=release.prepare(active,stage,alternate)
            with patch.object(release,'sync',side_effect=InterruptedError):
                with self.assertRaises(InterruptedError):
                    release.select_release(active,alternate,after,before)
            release.select_release(active,alternate,after,before)
            self.assertEqual((active/'veto.py').read_text(),'candidate veto.py')
            release.select_release(active,alternate,before,after)
            release.select_release(active,alternate,before,after)
            self.assertEqual(release.fingerprint(active),before)
            (alternate/'veto.py').write_text('unreviewed')
            with self.assertRaisesRegex(RuntimeError,'unreviewed'):
                release.select_release(active,alternate,after,before)

if __name__=='__main__':unittest.main()
