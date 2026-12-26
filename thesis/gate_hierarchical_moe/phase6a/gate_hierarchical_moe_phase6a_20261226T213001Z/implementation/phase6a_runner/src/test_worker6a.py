"""Run source-bound tests under the verified Phase 6A resource guard."""
import hashlib,json,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT/'tests'))
import guard_identity6a,design6a,store6a
if not guard_identity6a.guarded():raise RuntimeError('verified resource guard required')
suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_*.py');result=unittest.TextTestRunner(verbosity=2).run(suite)
if result.wasSuccessful():
 source=design6a.sources(ROOT);identity=hashlib.sha256(json.dumps(source,sort_keys=True).encode()).hexdigest();value={'status':'pass_guarded_source_bound_tests','source_sha256':source,'test_count':result.testsRun,'scope':'synthetic tests only; full connected rehearsal remains separate'};store6a.put_once(ROOT/'receipts/tests'/('RESULT_'+identity+'.json'),store6a.encode(value));print(json.dumps({'status':value['status'],'test_count':result.testsRun,'source_identity':identity}),flush=True)
raise SystemExit(0 if result.wasSuccessful() else 1)
