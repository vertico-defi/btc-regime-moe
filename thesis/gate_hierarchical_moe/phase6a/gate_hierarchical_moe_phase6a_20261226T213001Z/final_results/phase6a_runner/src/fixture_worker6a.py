"""Run the actual scheduler to completion on an isolated synthetic fixture."""
import hashlib,json,os,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT/'tests'));os.environ['PHASE6A_FIXTURE_DELEGATE_PID']=str(os.getpid())
import design6a,fixture_build6a,guard_identity6a,preinspect6a,scheduler6a,scope6a,store6a
if not scope6a.fixture(ROOT) or not guard_identity6a.guarded():raise RuntimeError('guarded synthetic fixture required')
production=scope6a.production_root(ROOT)
if design6a.sources(ROOT)!=design6a.sources(production):raise ValueError('fixture source differs from production')
fixture_build6a.build(guard_identity6a.guarded)
# The shell fixture is created by the same committed calculation used publicly.
import inspection_fixture6a
suite=unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_*.py');result=unittest.TextTestRunner(verbosity=2).run(suite)
if not result.wasSuccessful():raise RuntimeError('fixture source tests failed')
source=design6a.sources(ROOT);store6a.put_once(ROOT/'receipts/SOURCE_TESTS.json',store6a.encode({'status':'pass_guarded_source_bound_tests','source_sha256':source,'test_count':result.testsRun,'scope':'synthetic_only'}));preinspect6a.run(guard_identity6a.guarded);design6a.seal(ROOT,guard_identity6a.guarded);v=scheduler6a.run(guard_identity6a.guarded)
if v.get('status')!='pass_postfreeze_scheduler':raise ValueError('synthetic scheduler incomplete')
archive=json.loads((ROOT/'ARCHIVE_VERIFIED.json').read_text())
if design6a.sources(ROOT)!=design6a.sources(production):raise ValueError('production source changed during synthetic rehearsal')
if archive.get('status')!='pass_independent_synthetic_archive_verification' or archive['independent'].get('status')!='pass_independent_phase6a_synthetic_review':raise ValueError('synthetic archive incomplete')
for stage in ('implementation','pilot','final_results'):
 r=json.loads((ROOT/'publication/receipts'/f'{stage}.json').read_text())
 if r.get('status')!='verified_synthetic_local_git' or r.get('network_isolation')!='bwrap-unshare-all':raise ValueError('synthetic Git isolation')
names=['receipts/FIXTURE_INPUTS.json','DESIGN_FROZEN.json','CONFIG_FROZEN.json','pilot/INTEGRATED_VERIFIED.json','pilot/RECOVERY_VERIFIED.json','receipts/PRODUCTION_ACCOUNTS.json','receipts/ACCOUNT_LOCK.json','receipts/SCORING_VERIFIED.json','receipts/SCORING_COMPLETENESS.json','receipts/DIAGNOSTICS_COMPLETENESS.json','receipts/POST_PRODUCTION_INSPECTION.json','SCIENCE_COMPLETE.json','ARCHIVE_VERIFIED.json']+[f'publication/receipts/{x}.json' for x in ('implementation','pilot','final_results')]+[f'receipts/stages/{x}.json' for x in scheduler6a.STAGES]
record={'status':'pass_full_connected_synthetic_rehearsal','scope':'synthetic_only','protocol_sha256':design6a.sha(ROOT/'PROTOCOL.md'),'fixture_root':str(ROOT),'source_sha256':source,'fixture_evidence_sha256':{name:design6a.sha(ROOT/name) for name in names},'stage_count':len(scheduler6a.STAGES),'network_isolated_git_verified':True,'independent_archive_verified':True,'no_recursive_rehearsal':True};store6a.put_once(production/'receipts/SYNTHETIC_END_TO_END_V2.json',store6a.encode(record));print(json.dumps({'status':record['status'],'scope':record['scope'],'stage_count':record['stage_count']}),flush=True)
