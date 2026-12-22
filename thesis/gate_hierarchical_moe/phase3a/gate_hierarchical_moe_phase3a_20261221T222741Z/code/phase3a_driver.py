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

def fit(fold,seed):
 import bank,allocators,compile_streams
 paths.status('training',fold=fold,seed=seed,step='bank');bank.fit_bank(fold,seed)
 paths.status('training',fold=fold,seed=seed,step='forecasts');bank.build_forecasts(fold,seed)
 paths.status('training',fold=fold,seed=seed,step='allocators');allocators.fit_allocators(fold,seed)
 paths.status('training',fold=fold,seed=seed,step='streams');compile_streams.compile_streams(fold,seed);compile_streams.calibrate_C(fold,seed);compile_streams.compile_E(fold,seed)

def main():
 import phase3a_freeze
 # Fixture and validation gates must be genuine, separately rooted, and cannot publish.
 fixture=P/'review/integration_fixture.json';tests=P/'review/integration_tests.json'
 for f in (fixture,tests):
  if not f.exists() or json.loads(f.read_text()).get('status')!='pass':raise RuntimeError('required verified integration gate missing: '+str(f))
 _,dh=phase3a_freeze.design();paths.status('design_frozen',design_sha256=dh);publish('implementation')
 fit(1,42);paths.pilot(dh);publish('verified_pilot')
 for fold in (1,2,3):
  for seed in (42,43,44):
   if (fold,seed)!=(1,42):fit(fold,seed)
 _,ch=phase3a_freeze.config();paths.status('config_frozen',config_sha256=ch);paths.production(ch)
 import phase3a_evaluate,phase3a_report,phase3a_package
 paths.status('evaluation');phase3a_evaluate.evaluate()
 paths.status('reporting');phase3a_report.write()
 paths.status('archive');archive=phase3a_package.package()
 publication=publish('final_results')
 state='PHASE3A_COMPLETE' if publication.get('status') in ('published','unchanged') else 'PHASE3A_SCIENCE_COMPLETE_GITHUB_PENDING'
 paths.status(state,archive=archive,github=publication);print(state,flush=True)
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--publish-only',action='store_true');args=ap.parse_args()
 if args.publish_only:print(json.dumps(publish('final_results')))
 else:
  try:main()
  except BaseException as e:
   paths.status('blocked',error_type=type(e).__name__,detail=str(e)[:1000],resume='./run_phase3a.sh --resume');traceback.print_exc();raise
