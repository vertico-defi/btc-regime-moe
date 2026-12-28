"""Synthetic dashboard row-integrity tests; no account or feed access."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit_retry_dashboard_reopen import view_rows
class Tests(unittest.TestCase):
 def test_exact_five(self):self.assertEqual(set(view_rows('VOL x\nNET x\nFIX x\nGATE x\nREG x\n')) ,{'VOL','NET','FIX','GATE','REG'})
 def test_missing_and_duplicate_fail(self):
  for text in ('VOL x\nNET x\nFIX x\nGATE x\n','VOL x\nNET x\nFIX x\nGATE x\nREG x\nREG y\n'):
   with self.assertRaises(ValueError):view_rows(text)
if __name__=='__main__':unittest.main()
