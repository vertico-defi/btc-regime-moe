"""Run the isolated recovery tests under the expansion resource guard."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_recovery_review.py')
raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1)
