import sys,unittest
from pathlib import Path
p=Path(__file__).resolve().parent
sys.path.insert(0,str(p))
r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.discover(str(p),pattern='test_*.py'))
if r.skipped: raise SystemExit('skipped tests are not accepted: '+repr(r.skipped))
raise SystemExit(0 if r.wasSuccessful() else 1)
