"""Single restartable Phase 3A stage graph. Scientific stages are serial."""
import argparse,json,os,sys,traceback
from pathlib import Path
import phase3a_run_paths as paths
P=Path(__file__).resolve().parent.parent

def publish(milestone):
 import phase3a_publish
 try:return phase3a_publish.publish(milestone)
 except Exception as e:
  d={'stage':milestone,'status':'pending','reason':str(e).replace(str(Path.home()),'<HOME>')[:1000]};paths.atomic(P/'github_status.json',d);return d

def resource_check(stage):
 """Keep a conservative local free-space and available-memory reserve."""
 import shutil,time
 for attempt in range(4):
  free=shutil.disk_usage(P).free
  fields={}
  for line in Path('/proc/meminfo').read_text().splitlines():
   name,_,rest=line.partition(':')
   if name=='MemAvailable':fields[name]=int(rest.split()[0])*1024
  available=fields.get('MemAvailable',0)
  if free>=20*1024**3 and available>=2*1024**3:
   paths.status('resource_check',stage=stage,disk_free_bytes=free,memory_available_bytes=available);return
  if attempt<3:
   paths.status('resource_backoff',stage=stage,disk_free_bytes=free,memory_available_bytes=available,attempt=attempt+1);time.sleep(30)
 raise RuntimeError('resource reserve unavailable: requires 20 GiB disk and 2 GiB available memory; resume after freeing capacity')

def fit(fold,seed):
 import bank,allocators,compile_streams
 resource_check(f'fit_{fold}_{seed}')
 paths.status('training',fold=fold,seed=seed,step='bank');bank.fit_bank(fold,seed)
 paths.status('training',fold=fold,seed=seed,step='forecasts');bank.build_forecasts(fold,seed)
 paths.status('training',fold=fold,seed=seed,step='allocators');allocators.fit_allocators(fold,seed)
 paths.status('training',fold=fold,seed=seed,step='streams');compile_streams.compile_streams(fold,seed);compile_streams.calibrate_C(fold,seed);compile_streams.compile_E(fold,seed)

def graph(stages,keys):
 """The same ordered dependency graph is used by production and isolation fixtures."""
 dh=stages['design']()
 stages['fit'](1,42)
 stages['pilot'](dh)
 stages['publish']('verified_pilot')
 for fold,seed in keys:
  if (fold,seed)!=(1,42):stages['fit'](fold,seed)
 ch=stages['config']()
 stages['production'](ch)
 stages['verify_config'](ch)
 stages['evaluate']()
 stages['report']()
 stages['verify_config'](ch)
 archive=stages['archive']()
 publication=stages['publish']('final_results')
 return archive,publication

def fixture():
 """Run isolated component fixtures; do not assert end-to-end equivalence."""
 import tempfile,subprocess
 import phase3a_evaluate, phase3a_report, phase3a_package, evaluation_fixture, fitting_fixture
 with tempfile.TemporaryDirectory(prefix='phase3a-driver-fixture-') as td:
  checkout=Path('/tmp/gate_phase3a_publication_20261221/thesis/publication')
  for name in ('publish.py','test_publish.py'):
   if not (checkout/name).is_file():raise RuntimeError('missing scoped publisher fixture '+name)
  publisher_hashes={name:paths.sha(checkout/name) for name in ('publish.py','test_publish.py')}
  root=Path(td); evaluation=phase3a_evaluate.fixture(root/'evaluation'); workspace=root/'fit';state={}
  def fixture_fit(fold,seed):
   if (fold,seed)!=(1,42):raise ValueError('fixture supports its single synthetic bank only')
   state['train']=fitting_fixture.train(workspace)
  def fixture_pilot(dh):
   if dh!='fixture-design' or state['train']['status']!='pass':raise ValueError('fixture design or fitting failure')
   state['pilot']=fitting_fixture.pilot(workspace)
  def fixture_config():
   if state['pilot']['status']!='pass':raise ValueError('fixture pilot failure')
   return 'fixture-config'
  def fixture_production(ch):
   if ch!='fixture-config':raise ValueError('fixture config failure')
   state['production']=fitting_fixture.production(workspace)
  def fixture_verify(ch):
   if ch!='fixture-config' or state['production']['status']!='pass':raise ValueError('fixture production failure')
  def fixture_evaluate():state['review']=evaluation_fixture.run(root/'full_evaluation',fitting_root=workspace)
  def fixture_report():phase3a_report.fixture(state['review'])
  def fixture_archive():return phase3a_package.fixture(state['review'])
  def fixture_publish(milestone):
   publication=subprocess.run([sys.executable,'-B','-m','unittest','-v','test_publish.PublicationTest.test_success_and_repeat','test_publish.PublicationTest.test_rejected_push_then_retry'],cwd=checkout,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
   if publication.returncode:raise RuntimeError('isolated scoped mock publication failed: '+publication.stdout[-2000:])
   return {'status':'published','milestone':milestone,'local_mock_only':True}
  stages={'design':lambda:'fixture-design','fit':fixture_fit,'pilot':fixture_pilot,'publish':fixture_publish,'config':fixture_config,'production':fixture_production,'verify_config':fixture_verify,'evaluate':fixture_evaluate,'report':fixture_report,'archive':fixture_archive}
  archive,pub=graph(stages,[(1,42)])
  if pub.get('status')!='published' or archive.get('crc')!='pass':raise ValueError('fixture archive or publication failed')
  result={'status':'pass','scope':'complete_same_driver_end_to_end','fixture_only':True,'evaluation_component':evaluation,'archive_sha256':archive['sha256'],'archive_crc':archive['crc'],'local_mock_publication':'pass: success, unchanged, rejection and retry against disposable bare repository','publisher_source_sha256':publisher_hashes,'limitations':['synthetic adapters replace historical bank and allocation data loaders','synthetic replay account days are padded for annual evaluation','one bank is fitted for the isolated fixture'],'production_markers_created':False,'launcher_sha256':paths.sha(P/'run_phase3a.sh'),'code_sha256':{p.name:paths.sha(p) for p in sorted((P/'code').glob('*.py'))}}
  paths.atomic(P/'review/integration_fixture.json',result)
  print(json.dumps(result,indent=2),flush=True)

def integration_tests():
 import subprocess
 names=sorted(p.name for p in (P/'code').glob('*.py'))
 hashes={name:paths.sha(P/'code'/name) for name in names}
 receipt=P/'review/integration_tests.json'
 if receipt.exists():
  old=json.loads(receipt.read_text())
  if old.get('status')=='pass' and old.get('scope')=='integration_tests' and old.get('code_sha256')==hashes:return old
 env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
 proc=subprocess.run([sys.executable,'-B','-m','unittest','discover','-s',str(P/'code'),'-p','test_*.py'],cwd=P,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=1800)
 (P/'review/integration_tests.log').write_text(proc.stdout)
 if proc.returncode:raise RuntimeError('integration tests failed; see review/integration_tests.log')
 result={'status':'pass','scope':'integration_tests','production_markers_created':False,'code_sha256':hashes,'log_sha256':paths.sha(P/'review/integration_tests.log')}
 paths.atomic(receipt,result);return result

def main():
 import phase3a_freeze
 # Fixture and validation gates must be genuine, separately rooted, and cannot publish.
 integration_tests()
 fixture_path=P/'review/integration_fixture.json';tests=P/'review/integration_tests.json'
 def evidence_ok(f,scope):
  if not f.exists():return False
  receipt=json.loads(f.read_text())
  if receipt.get('status')!='pass' or receipt.get('scope')!=scope or receipt.get('production_markers_created') is not False:return False
  expected={p.name:paths.sha(p) for p in (P/'code').glob('*.py')}
  if receipt.get('code_sha256')!=expected:return False
  if f==fixture_path and receipt.get('launcher_sha256')!=paths.sha(P/'run_phase3a.sh'):return False
  return True
 if not evidence_ok(fixture_path,'complete_same_driver_end_to_end'):fixture()
 if not evidence_ok(fixture_path,'complete_same_driver_end_to_end'):raise RuntimeError('same-driver integration fixture evidence missing or stale')
 if not evidence_ok(tests,'integration_tests'):raise RuntimeError('integration test evidence missing or stale')
 import phase3a_evaluate,phase3a_report,phase3a_package
 def design_stage():
  _,dh=phase3a_freeze.design();paths.status('design_frozen',design_sha256=dh);publish('implementation');return dh
 def config_stage():
  _,ch=phase3a_freeze.config();paths.status('config_frozen',config_sha256=ch);return ch
 def verify_config(ch):
  _,verified=phase3a_freeze.config()
  if verified!=ch:raise ValueError('configuration changed before downstream stage')
 def evaluate_stage():resource_check('evaluation');paths.status('evaluation');return phase3a_evaluate.evaluate()
 def report_stage():paths.status('reporting');return phase3a_report.write()
 def archive_stage():resource_check('archive');paths.status('archive');return phase3a_package.package()
 def pilot_stage(dh):resource_check('pilot');return paths.pilot(dh)
 def production_stage(ch):resource_check('production');return paths.production(ch)
 stages={'design':design_stage,'fit':fit,'pilot':pilot_stage,'publish':publish,'config':config_stage,'production':production_stage,'verify_config':verify_config,'evaluate':evaluate_stage,'report':report_stage,'archive':archive_stage}
 archive,publication=graph(stages,[(f,s) for f in (1,2,3) for s in (42,43,44)])
 state='PHASE3A_COMPLETE' if publication.get('status') in ('published','unchanged') else 'PHASE3A_SCIENCE_COMPLETE_GITHUB_PENDING'
 paths.status(state,archive=archive,github=publication);print(state,flush=True)

def publish_only():
 archive=P/'ARCHIVE_VERIFIED.json';evaluation=P/'review/EVALUATION_COMMIT.json'
 milestone='verified_progress'
 if archive.exists() and evaluation.exists():
  import phase3a_package
  d=json.loads(archive.read_text());e=json.loads(evaluation.read_text());z=P/phase3a_package.NAME
  if e.get('status')!='pass' or not z.is_file() or phase3a_package.sha(z)!=d.get('sha256'):raise ValueError('final publication requires verified evaluation and archive')
  phase3a_package.audit(z);milestone='final_results'
 return publish(milestone)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--publish-only',action='store_true');ap.add_argument('--fixture',action='store_true');args=ap.parse_args()
 if args.publish_only:print(json.dumps(publish_only()))
 elif args.fixture:fixture()
 else:
  try:main()
  except BaseException as e:
   import errno
   retryable=isinstance(e,OSError) and e.errno in (errno.EAGAIN,errno.EINTR,errno.ETIMEDOUT,errno.ECONNRESET,errno.ECONNREFUSED,errno.ENETUNREACH)
   paths.status('blocked',error_type=type(e).__name__,detail=str(e)[:1000],retryable=retryable,resume='./run_phase3a.sh --resume');traceback.print_exc();raise
