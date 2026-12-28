"""Synthetic tests for the read-only standby edit-scope safeguard."""
import json,os,sys,unittest,uuid
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import standby_edit_guard as guard
class Tests(unittest.TestCase):
 def prepare(self):
  base=HERE.parent/'tmp/synthetic'/('edit_guard_'+uuid.uuid4().hex);root=base/'gate_moe_forward_five';src=root/'src';src.mkdir(mode=0o700,parents=True);(src/'standby_entry.py').write_text("SOURCES=('standby_worker.py',)\n");(src/'standby_readiness.py').write_text("REQUIRED_SOURCE={'legacy_boundary_check.py'}\nREQUIRED_TESTS={'test_legacy_boundary_check.py'}\n");(root/'source_tests_v2_receipt.json').write_text(json.dumps({'source_sha256':{'local/five_models.py':'x','inherited/stream.py':'y'}}));(root/'pilot_entry_tests_v9_receipt.json').write_text(json.dumps({'source_sha256':{'five_pilot_plan.py':'z'}}));folder=root/'production/run';folder.mkdir(mode=0o700,parents=True);(root/'production/standby_supervisor.json').write_text(json.dumps({'folder':str(folder),'supervisor_pid':10}));return root
 def test_bindings_include_candidate_suite_and_sealed_sources(self):
  root=self.prepare();paths,state=guard.bindings(root);self.assertIn((root/'src/legacy_boundary_check.py').resolve(),paths);self.assertIn((root/'src/test_legacy_boundary_check.py').resolve(),paths);self.assertIn((root/'src/standby_worker.py').resolve(),paths);self.assertIn((root/'src/five_models.py').resolve(),paths);self.assertEqual(state['supervisor_pid'],10)
 def test_direct_and_parent_scope_conflicts(self):
  root=self.prepare();(root/'pilot').mkdir();(root/'logs').mkdir();paths,_=guard.bindings(root);self.assertTrue(guard.conflicts([root/'src/legacy_boundary_check.py'],paths));self.assertTrue(guard.conflicts([root/'src'],paths));self.assertTrue(guard.conflicts([root/'production/run/paper.sqlite3'],paths));self.assertTrue(guard.conflicts([root/'pilot/assessment.json'],paths));self.assertTrue(guard.conflicts([root/'logs/baseline.jsonl'],paths));self.assertTrue(guard.conflicts([root/'space_budget.json'],paths));self.assertFalse(guard.conflicts([root/'src/new_isolated_candidate.py'],paths))
 def test_supervisor_identity_must_remain_stable(self):
  info={'pid':10,'ticks':42,'uid':os.getuid(),'state':'S','cwd':'/tmp','args':['python','standby_supervisor.py']}
  with patch.object(guard.service_identity,'proc_identity',return_value=info):self.assertEqual(guard.active({'supervisor_pid':10})['start_ticks'],42)
  with patch.object(guard.service_identity,'proc_identity',side_effect=[info,dict(info,ticks=43)]):
   with self.assertRaisesRegex(ValueError,'identity changed'):guard.active({'supervisor_pid':10})
 def test_invalid_source_binding_fails_closed(self):
  root=self.prepare();(root/'source_tests_v2_receipt.json').write_text(json.dumps({'source_sha256':{'unrecognized/other.py':'x'}}))
  with self.assertRaisesRegex(ValueError,'unexpected source binding'):guard.bindings(root)
if __name__=='__main__':unittest.main()
