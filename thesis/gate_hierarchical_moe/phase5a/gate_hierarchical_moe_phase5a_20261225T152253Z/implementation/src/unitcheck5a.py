"""Run isolated registry and trade-matching regression checks under guard."""
import json,unittest
import test_stageplan5a,test_trade_diagnostics5a,test_ranking5a,test_diagnostics5a

def run(root,ctx):
 if ctx.guard() is not True:raise RuntimeError('fixture requires resource guard')
 loader=unittest.defaultTestLoader;suite=unittest.TestSuite([loader.loadTestsFromModule(test_stageplan5a),loader.loadTestsFromModule(test_trade_diagnostics5a),loader.loadTestsFromModule(test_ranking5a),loader.loadTestsFromModule(test_diagnostics5a)])
 result=unittest.TextTestRunner(verbosity=2).run(suite)
 if not result.wasSuccessful() or result.skipped:raise ValueError('unit test failure or skip')
 row={'status':'pass_synthetic_unit_tests','tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'limitations':'not full connected scheduler rehearsal'}
 (root/'receipts/unit_fixture.json').write_text(json.dumps(row,sort_keys=True)+'\n');print(json.dumps(row,sort_keys=True),flush=True)
