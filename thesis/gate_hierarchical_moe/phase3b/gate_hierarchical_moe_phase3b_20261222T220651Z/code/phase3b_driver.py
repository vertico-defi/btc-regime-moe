"""Restartable single-worker Phase 3B dependency graph."""
import argparse,json,os,shutil,subprocess,sys,time,traceback
from pathlib import Path
import phase3b_run_paths as paths
from phase3b_registry import FOLDS,SEEDS
P=Path(__file__).resolve().parent.parent

def resource_check(stage):
 for attempt in range(4):
  free=shutil.disk_usage(P).free;available=0
  for line in Path('/proc/meminfo').read_text().splitlines():
   if line.startswith('MemAvailable:'):available=int(line.split()[1])*1024
  if free>=20*1024**3 and available>=2*1024**3:paths.status('resource_check',stage=stage,disk_free_bytes=free,memory_available_bytes=available);return
  if attempt<3:paths.status('resource_backoff',stage=stage,attempt=attempt+1,disk_free_bytes=free,memory_available_bytes=available);time.sleep(30)
 raise RuntimeError('resource reserve unavailable: requires 20 GiB disk and 2 GiB available memory')

def publish(stage):
 import phase3b_publish
 try:return phase3b_publish.publish(stage)
 except Exception as e:
  d={'stage':stage,'status':'pending','reason':str(e).replace(str(Path.home()),'<HOME>')[:1000]};paths.atomic(P/'github_status.json',d);return d

def fit_cell(fold,seed):
 import phase3b_training,phase3b_streams
 resource_check(f'fit_{fold}_{seed}');paths.status('training',fold=fold,seed=seed,step='fit');phase3b_training.fit_cell(fold,seed)
 paths.status('training',fold=fold,seed=seed,step='inference');phase3b_streams.compile_cell(fold,seed)
 paths.status('training',fold=fold,seed=seed,step='calibration');phase3b_streams.calibrate_C(fold,seed);phase3b_streams.compile_E(fold,seed)

def graph(stages,keys):
 design=stages['design']();stages['fit'](1,42);stages['pilot'](design);stages['publish']('verified_pilot')
 for fold,seed in keys:
  if (fold,seed)!=(1,42):stages['fit'](fold,seed)
 config=stages['config']();stages['production'](config);stages['verify_config'](config);stages['evaluate']();stages['report']();stages['verify_config'](config);archive=stages['archive']();publication=stages['publish']('final_results');return archive,publication

def integration_tests():
 names=sorted(q.name for q in (P/'code').glob('*.py'));hashes={name:paths.sha(P/'code'/name) for name in names};launcher=paths.sha(P/'run_phase3b.sh');target=P/'review/integration_tests.json'
 if target.exists():
  old=json.loads(target.read_text())
  if old.get('status')=='pass' and old.get('code_sha256')==hashes and old.get('launcher_sha256')==launcher:return old
 env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
 proc=subprocess.run([sys.executable,'-B','-m','unittest','discover','-s',str(P/'code'),'-p','test_*.py'],cwd=P,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=1800);(P/'review/integration_tests.log').write_text(proc.stdout)
 if proc.returncode:raise RuntimeError('integration tests failed; see review/integration_tests.log')
 out={'status':'pass','scope':'integration_tests','production_markers_created':False,'code_sha256':hashes,'launcher_sha256':launcher,'log_sha256':paths.sha(P/'review/integration_tests.log')};paths.atomic(target,out);return out

def fixture():
 import phase3b_fixture
 return phase3b_fixture.run()

def verify_only():
 import phase3b_package,phase3b_verify_review
 q=P/'ARCHIVE_VERIFIED.json';d=json.loads(q.read_text());archive=P/phase3b_package.NAME
 if phase3b_package.sha(archive)!=d['sha256']:raise ValueError('archive digest mismatch')
 phase3b_package.audit(archive)
 import tempfile,zipfile
 with tempfile.TemporaryDirectory(prefix='p3b-verify-only-') as td:
  with zipfile.ZipFile(archive) as z:z.extractall(td)
  return phase3b_verify_review.check(td)

def publish_only():
 q=P/'ARCHIVE_VERIFIED.json';e=P/'review/EVALUATION_COMMIT.json'
 if not q.exists() or not e.exists():raise RuntimeError('final verified archive and evaluation required for publication-only')
 verify_only();return publish('final_results')

def main():
 import phase3b_freeze,phase3b_pilot,phase3b_evaluate,phase3b_report,phase3b_package
 integration_tests();inventory={q.name:paths.sha(q) for q in sorted((P/'code').glob('*.py'))};f=P/'review/integration_fixture.json';stale=True
 publisher={q.name:paths.sha(q) for q in sorted((P/'publication_fixture').glob('*.py'))}
 if f.exists():
  d=json.loads(f.read_text());stale=d.get('status')!='pass' or d.get('scope')!='complete_same_driver_end_to_end' or d.get('production_markers_created') is not False or d.get('code_sha256')!=inventory or d.get('publisher_fixture_sha256')!=publisher or d.get('launcher_sha256')!=paths.sha(P/'run_phase3b.sh')
 if stale:fixture()
 d=json.loads(f.read_text())
 if d.get('status')!='pass' or d.get('scope')!='complete_same_driver_end_to_end' or d.get('code_sha256')!=inventory or d.get('publisher_fixture_sha256')!=publisher or d.get('launcher_sha256')!=paths.sha(P/'run_phase3b.sh'):raise ValueError('complete source-bound driver fixture required')
 def design_stage():
  _,h=phase3b_freeze.design();paths.status('design_frozen',design_sha256=h);publish('implementation');return h
 def pilot_stage(h):resource_check('pilot');return phase3b_pilot.pilot(h)
 def config_stage():
  _,h=phase3b_freeze.config();paths.status('config_frozen',config_sha256=h);return h
 def prod_stage(h):resource_check('production');return paths.production(h)
 def verify_config(h):
  _,q=phase3b_freeze.config()
  if q!=h:raise ValueError('configuration changed')
 def eval_stage():resource_check('evaluation');paths.status('evaluation');return phase3b_evaluate.evaluate()
 def report_stage():paths.status('reporting');return phase3b_report.write()
 def archive_stage():resource_check('archive');paths.status('archive');return phase3b_package.package()
 stages={'design':design_stage,'fit':fit_cell,'pilot':pilot_stage,'publish':publish,'config':config_stage,'production':prod_stage,'verify_config':verify_config,'evaluate':eval_stage,'report':report_stage,'archive':archive_stage}
 archive,publication=graph(stages,[(f,s) for f in FOLDS for s in SEEDS]);result='PHASE3B_COMPLETE' if publication.get('status') in ('published','unchanged') else 'PHASE3B_SCIENCE_COMPLETE_GITHUB_PENDING';paths.status(result,archive=archive,github=publication);print(result,flush=True)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--fixture',action='store_true');ap.add_argument('--verify-only',action='store_true');ap.add_argument('--publish-only',action='store_true');args=ap.parse_args()
 try:
  if args.fixture:fixture()
  elif args.verify_only:print(json.dumps(verify_only()))
  elif args.publish_only:print(json.dumps(publish_only()))
  else:main()
 except BaseException as e:
  import errno
  transient=isinstance(e,OSError) and e.errno in (errno.EAGAIN,errno.EINTR,errno.ETIMEDOUT,errno.ECONNRESET,errno.ECONNREFUSED,errno.ENETUNREACH)
  if not (args.fixture or args.verify_only or args.publish_only):paths.status('blocked',error_type=type(e).__name__,detail=str(e)[:1000],retryable=transient,resume='./run_phase3b.sh --resume')
  traceback.print_exc();raise
