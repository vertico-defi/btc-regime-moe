"""Guarded entry point for the complete receipt-driven Phase 6A experiment."""
import json,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path[:0]=[str(HERE),str(ROOT/'tests')]
import design6a,guard_identity6a,preinspect6a,scheduler6a,store6a
if not guard_identity6a.guarded():raise RuntimeError('verified resource guard required')
if not (ROOT/'DESIGN_FROZEN.json').exists():
 suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_*.py');result=unittest.TextTestRunner(verbosity=2).run(suite)
 if not result.wasSuccessful():raise RuntimeError('source-bound tests failed')
 store6a.put_once(ROOT/'receipts/SOURCE_TESTS.json',store6a.encode({'status':'pass_guarded_source_bound_tests','source_sha256':design6a.sources(ROOT),'test_count':result.testsRun,'scope':'production implementation, synthetic tests'}))
 import inspection_fixture6a
 preinspect6a.run(guard_identity6a.guarded)
 design6a.seal(ROOT,guard_identity6a.guarded)
result=scheduler6a.run(guard_identity6a.guarded)
if result.get('status')!='pass_postfreeze_scheduler':raise RuntimeError('scheduler did not finish')
import final_verify6a
final_verify6a.run(guard_identity6a.guarded)
