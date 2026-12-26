"""Run small synthetic tests under the real resource guard."""
import hashlib,json,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT/'tests'))
import parent_audit5c as auth,store5c
if __name__=='__main__':
 if not auth.guarded():raise RuntimeError('physical resource guard required')
 suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_*.py');result=unittest.TextTestRunner(verbosity=2).run(suite)
 if result.wasSuccessful():
  paths=sorted((ROOT/'phase5c_runner/src').glob('*.py'))+sorted((ROOT/'tests').glob('*.py'))+[ROOT/'phase5c_runner/launch.sh'];sources={p.relative_to(ROOT).as_posix():auth.sha(p) for p in paths};identity=hashlib.sha256(json.dumps(sources,sort_keys=True).encode()).hexdigest();receipt={'status':'pass_guarded_synthetic_tests','count':result.testsRun,'source_sha256':sources,'limits':'Unit and synthetic checks only; not a connected rehearsal.'};store5c.put_once(ROOT/'receipts/tests'/('RESULT_'+identity+'.json'),store5c.encode(receipt));print(json.dumps({'status':receipt['status'],'count':result.testsRun,'source_identity':identity}),flush=True)
 raise SystemExit(0 if result.wasSuccessful() else 1)
