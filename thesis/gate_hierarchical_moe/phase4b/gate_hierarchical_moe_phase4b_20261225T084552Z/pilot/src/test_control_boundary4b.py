"""Synthetic checks that fixture reuse cannot disable real-data controls."""
import unittest
from unittest.mock import patch
import linked4b
class ControlBoundary(unittest.TestCase):
 def test_production_always_rejects_synthetic_diagonal(self):
  rows=[dict(contrast='T_diag',block_days=L,estimate=0.,lower=0.,upper=0.,valid=5000) for L in (7,3,14)]
  with patch.object(linked4b,'summarize',return_value=(None,None,None,None,rows)):
   with self.assertRaisesRegex(ValueError,'Phase 4A diagonal control'):
    linked4b.analyze([])
 def test_rejects_missing_registered_real_control(self):
  rows=[dict(contrast='T_diag',block_days=7,estimate=linked4b.CONTROL_POINT,
             lower=linked4b.CONTROL[7][0],upper=linked4b.CONTROL[7][1],valid=5000)]
  with patch.object(linked4b,'summarize',return_value=(None,None,None,None,rows)):
   with self.assertRaisesRegex(ValueError,'incomplete'):
    linked4b.analyze([])
 def test_diagonal_production_wrapper_always_checks(self):
  rows=[dict(block_days=L,estimate=0.,lower=0.,upper=0.,valid=5000) for L in (7,3,14)]
  with patch.object(linked4b,'diagonal_calculations',return_value=rows):
   with self.assertRaisesRegex(ValueError,'Phase 4A diagonal control'):
    linked4b.diagonal_control([])
