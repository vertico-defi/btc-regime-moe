"""Guard-owned complete, resumable Phase 5C worker."""
import json,sys,unittest,hashlib,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import parent_audit5c as auth,rehearsal5c,freeze5c,scheduler5c,store5c

def run():
 if not auth.guarded():raise RuntimeError('physical resource guard required')
 if not (ROOT/'DESIGN_FROZEN.json').exists():
  sys.path.insert(0,str(ROOT/'tests'));suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_*.py');result=unittest.TextTestRunner(verbosity=2).run(suite)
  if not result.wasSuccessful():raise RuntimeError('source-bound tests failed')
  paths=sorted((ROOT/'phase5c_runner/src').glob('*.py'))+sorted((ROOT/'tests').glob('*.py'))+[ROOT/'phase5c_runner/launch.sh'];sources={p.relative_to(ROOT).as_posix():auth.sha(p) for p in paths}
  store5c.put_once(ROOT/'receipts/TESTS_VERIFIED_V2.json',store5c.encode({'status':'pass_guarded_synthetic_tests','count':result.testsRun,'source_sha256':sources,'limits':'Unit and synthetic checks only; separate connected rehearsal required.'}))
  scheduler5c.event(ROOT,'source_tests','verified');rehearsal5c.run(ROOT,auth.guarded);freeze5c.create(ROOT,auth.guarded);scheduler5c.event(ROOT,'design_freeze','verified')
 design=freeze5c.verify(ROOT);result=scheduler5c.run(ROOT,auth.guarded)
 if result.get('scope')!='production' or result.get('status')!='pass_downstream_pipeline':raise ValueError('incomplete production scheduler')
 archive=json.loads((ROOT/'ARCHIVE_VERIFIED.json').read_text());archive_path=ROOT/'review/accepted/phase5c_e5_neutral_control_review_small.zip'
 if archive.get('status')!='pass_independent_archive_verification' or archive.get('archive_sha256')!=auth.sha(archive_path):raise ValueError('archive acceptance failed')
 receipts={}
 for stage in ('implementation','pilot','final_results'):
  path=ROOT/'publication/receipts'/f'{stage}.json';v=json.loads(path.read_text())
  if v.get('status')!='verified':raise ValueError('publication acceptance failed '+stage)
  receipts[stage]={'commit':v['commit'],'receipt_sha256':auth.sha(path)}
 science=ROOT/'SCIENCE_COMPLETE.json'
 if json.loads(science.read_text()).get('status')!='pass_phase5c_science':raise ValueError('science acceptance failed')
 v={'status':'PHASE5C_COMPLETE','design_sha256':design,'science_sha256':auth.sha(science),'archive_sha256':auth.sha(archive_path),'archive_bytes':archive_path.stat().st_size,'publication':receipts,'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
 store5c.put_once(ROOT/'PHASE5C_COMPLETE.json',store5c.encode(v));scheduler5c.event(ROOT,'terminal_acceptance','verified');print(json.dumps(v),flush=True)
if __name__=='__main__':run()
