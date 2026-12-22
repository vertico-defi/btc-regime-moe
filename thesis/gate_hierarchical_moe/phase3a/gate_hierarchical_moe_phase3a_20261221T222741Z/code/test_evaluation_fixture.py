import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import evaluation_fixture,phase3a_evaluate

class EvaluationFixtureIsolation(unittest.TestCase):
 def test_no_real_tree_or_outside_tmp(self):
  with self.assertRaises(ValueError):evaluation_fixture.run(phase3a_evaluate.P/'forbidden')
 def test_patches_restored_when_evaluation_raises(self):
  before={name:getattr(phase3a_evaluate,name) for name in ('P','A','B','load_stream','resolver','year_grid','identity','read_phase3a','labels_for_purged','_u_check')}
  with tempfile.TemporaryDirectory() as tmp:
   with patch.object(phase3a_evaluate,'evaluate',side_effect=RuntimeError('injected failure')):
    with self.assertRaisesRegex(RuntimeError,'injected failure'):evaluation_fixture.run(Path(tmp)/'fixture')
  for name,value in before.items():self.assertIs(getattr(phase3a_evaluate,name),value,name)
