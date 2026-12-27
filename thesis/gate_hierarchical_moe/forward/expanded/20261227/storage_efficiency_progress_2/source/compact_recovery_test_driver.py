"""Run isolated compact journal recovery tests under the resource guard."""
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_compact_recovery_fixture.py')
raise SystemExit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1)
