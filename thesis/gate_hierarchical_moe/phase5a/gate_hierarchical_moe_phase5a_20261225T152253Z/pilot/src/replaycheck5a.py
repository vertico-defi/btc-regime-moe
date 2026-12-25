"""Run inherited replay integrity fixtures with Phase 5A key semantics."""
import json,unittest
import test_replay5a

def run(root,ctx):
 if ctx.guard() is not True:raise RuntimeError('fixture requires resource guard')
 suite=unittest.defaultTestLoader.loadTestsFromModule(test_replay5a);result=unittest.TextTestRunner(verbosity=2).run(suite)
 if not result.wasSuccessful() or result.skipped:raise ValueError('replay fixture failure or skip')
 row={'status':'pass_synthetic_replay_tests','tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'limitations':'not a real-data pilot or complete scheduler rehearsal'}
 (root/'receipts/replay_fixture.json').write_text(json.dumps(row,sort_keys=True)+'\n');print(json.dumps(row,sort_keys=True),flush=True)
