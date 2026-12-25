import sys,unittest
from pathlib import Path
p=Path(__file__).resolve().parent;sys.path.insert(0,str(p))
r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromName('test_fixture_publish_focus4b'))
if r.skipped:raise SystemExit('skips forbidden')
raise SystemExit(0 if r.wasSuccessful() else 1)
