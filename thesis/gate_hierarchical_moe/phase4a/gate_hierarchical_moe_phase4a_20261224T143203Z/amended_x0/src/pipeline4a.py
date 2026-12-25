"""Guarded Phase 4A feature and historical parity stages."""
import json,os,subprocess,sys
from inputs4a import ROOT
from feature_stage4a import atomic,run,sha,MONTHS,validate_extractions

def main():
 # A new rehearsal would overwrite the timed preflight evidence on resume.
 if len(sys.argv)>=2 and any((ROOT/n).exists() for n in ('DESIGN_FROZEN.json','x0_amendment_proposal.json','x0_amendment_seal.json')):
  if not os.environ.get('PHASE4A_GUARD_PID'):raise SystemExit('guard required')
  if sys.argv[1]=='run' and len(sys.argv)==2:
   if not (ROOT/'x0_amendment_proposal.json').is_file():raise RuntimeError('preserve and stage predecessor before resuming')
   from orchestrator4a import run as production
   production();return
  if sys.argv[1] not in ('verify','trace','archive','report','publish'):
   raise RuntimeError('frozen evidence protected, use guarded resume after amendment')
  from x0_seal4a import verify_active
  verify_active(ROOT)
 if len(sys.argv)==2 and sys.argv[1]=='rehearsal':
  if not os.environ.get('PHASE4A_GUARD_PID'):raise SystemExit('rehearsal requires resource guard')
  from synthetic_rehearsal4a import run as rehearsal
  rehearsal()
  # Record source-pinned tests including the independent offline fixture, then
  # continue into the existing production entry point under this same guard.
  os.environ['PHASE4A_OFFLINE_TEST']='1';sys.argv[1]='test';main()
  sys.argv[1]='run';main();return
 if len(sys.argv)>=2 and sys.argv[1]=='trace':
  if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('inspection requires guard')
  from inspect4a import run as inspect
  inspect(sys.argv[2:]);return
 if len(sys.argv)!=2 or sys.argv[1] not in ('run','support','inputcheck','test','gridcheck','controlpilot','p20pilot','baseline','provenance','scalercheck','labelaudit','recoverycheck','commoncheck','report','archive','publish','verify'):raise SystemExit('Only guarded feature, historical verification and support stages are available.')
 if not os.environ.get('PHASE4A_GUARD_PID'):raise SystemExit('worker requires resource guard')
 sources_before={p.name:sha(p) for p in sorted((ROOT/'phase4a_runner/src').glob('*.py'))}
 proc=subprocess.run([sys.executable,'-B','-m','unittest','discover','-s','src','-p','test_*.py','-v'],capture_output=True,text=True)
 (ROOT/'logs'/'feature_tests.log').write_text(proc.stdout+proc.stderr)
 if proc.returncode:raise RuntimeError('synthetic checks failed; inspect logs/feature_tests.log')
 if {p.name:sha(p) for p in sorted((ROOT/'phase4a_runner/src').glob('*.py'))}!=sources_before:raise RuntimeError('implementation changed during synthetic verification; rerun tests')
 if sys.argv[1]=='report':
  from report4a import run as report
  report();return
 if sys.argv[1]=='archive':
  from archive4a import run as archive
  archive();return
 if sys.argv[1]=='publish':
  from publish4a import attempt
  if not attempt('final_results'):raise RuntimeError('publication pending; inspect github_status.json')
  return
 if sys.argv[1]=='verify':
  from finalize4a import complete
  complete();return
 if sys.argv[1]=='commoncheck':
  from common_support4a import run as commoncheck
  atomic('phase4a_status.json',{'phase':'common_support_identity'})
  result=commoncheck()
  atomic('phase4a_status.json',{'phase':'common_support_verified_pipeline_incomplete','common_rows':result['common_rows'],'reason':'Integrated Phase 4A model pilot, production orchestration and downstream stages remain unimplemented.'})
  return
 if sys.argv[1]=='recoverycheck':
  import uuid
  from pilot_recovery4a import _extract_test
  atomic('phase4a_status.json',{'phase':'isolated_extraction_recovery_check'})
  result=_extract_test(ROOT/'pilot'/'recovery_precheck'/uuid.uuid4().hex)
  atomic('extraction_recovery_precheck.json',result)
  atomic('phase4a_status.json',{'phase':'extraction_recovery_precheck_passed_pipeline_incomplete','reason':'Integrated Phase 4A model pilot, production orchestration and downstream stages remain unimplemented.'})
  return
 if sys.argv[1]=='labelaudit':
  from label_audit4a import run as labelaudit
  atomic('phase4a_status.json',{'phase':'independent_training_label_audit'})
  result=labelaudit()
  atomic('phase4a_status.json',{'phase':'label_audit_passed_pipeline_incomplete','folds':len(result['records']),'reason':'Integrated Phase 4A model pilot, production orchestration and downstream stages remain unimplemented.'})
  return
 if sys.argv[1]=='scalercheck':
  from scaler_parity4a import run as scalercheck
  atomic('phase4a_status.json',{'phase':'historical_scaler_parity'})
  result=scalercheck()
  atomic('phase4a_status.json',{'phase':'historical_scaler_parity_verified_pipeline_incomplete','folds':len(result),'reason':'Integrated Phase 4A model pilot, production orchestration and downstream stages remain unimplemented.'})
  return
 if sys.argv[1]=='provenance':
  from code_provenance4a import run as provenance
  atomic('phase4a_status.json',{'phase':'reused_source_provenance'})
  result=provenance()
  atomic('phase4a_status.json',{'phase':'source_provenance_verified_pipeline_incomplete','reused_files':len(result['reused_code_sha256']),'reason':'Integrated Phase 4A model pilot, production orchestration and downstream stages remain unimplemented.'})
  return
 if sys.argv[1]=='baseline':
  from baseline4a import run as baseline
  atomic('phase4a_status.json',{'phase':'full_baseline_context_parity'})
  result=baseline()
  atomic('phase4a_status.json',{'phase':'baseline_context_verified_pipeline_incomplete','verified_cells':len(result['records']),'reason':'Integrated Phase 4A model pilot, production orchestration and downstream stages remain unimplemented.'})
  return
 if sys.argv[1]=='p20pilot':
  from p20_control_pilot4a import run as p20pilot
  atomic('phase4a_status.json',{'phase':'historical_p20_control_pilot'})
  result=p20pilot()
  atomic('phase4a_status.json',{'phase':'p20_control_pilot_verified_pipeline_incomplete','pilot':result,'reason':'Phase 4A model pilot, production orchestration and downstream stages remain unimplemented.'})
  return
 if sys.argv[1]=='controlpilot':
  from control_pilot4a import run as controlpilot
  atomic('phase4a_status.json',{'phase':'historical_native_control_pilot'})
  result=controlpilot()
  atomic('phase4a_status.json',{'phase':'native_control_pilot_verified_pipeline_incomplete','pilot':result,'reason':'Phase 4A model pilot, production orchestration and downstream stages remain unimplemented.'})
  return
 if sys.argv[1]=='gridcheck':
  from gridcheck4a import run as gridcheck
  atomic('phase4a_status.json',{'phase':'bounded_grid_reader_pilot'})
  result=gridcheck()
  atomic('phase4a_status.json',{'phase':'grid_reader_verified_pipeline_incomplete','grid_pilot':result,'reason':'Integrated pilot, training orchestration, replay and downstream pipeline remain unimplemented.'})
  return
 if sys.argv[1]=='test':
  sources={p.name:sha(p) for p in sorted((ROOT/'phase4a_runner/src').glob('*.py'))}
  atomic('synthetic_verification.json',{'status':'pass','scope':'synthetic tests only','code_sha256':sources})
  if os.environ.get('PHASE4A_OFFLINE_TEST')=='1':
   log=ROOT/'logs/offline_fixture.log';log.write_text(proc.stdout+proc.stderr)
   atomic('offline_fixture_verification.json',{'status':'pass','scope':'synthetic isolated offline fixture only','code_sha256':sources,'log_sha256':sha(log)})
  atomic('phase4a_status.json',{'phase':'synthetic_verification_passed_pipeline_incomplete','reason':'Integrated pilot, training orchestration, replay and downstream pipeline remain unverified.'})
  return
 if sys.argv[1]=='inputcheck':
  from inputcheck4a import run as inputcheck
  atomic('phase4a_status.json',{'phase':'independent_feature_verification'})
  result=inputcheck()
  atomic('phase4a_status.json',{'phase':'feature_numerics_verified_pipeline_incomplete','sampled_rows':result['sampled_rows'],'reason':'Integrated pilot, training orchestration, replay and downstream pipeline remain unimplemented.'})
  return
 if sys.argv[1]=='support':
  from support_counts4a import run as support
  history=json.loads((ROOT/'historical_forecast_parity.json').read_text());bounds=json.loads((ROOT/'feature_boundaries.json').read_text())
  if history['status']!='pass' or len(history['records'])!=9 or bounds['status']!='pass' or bounds['boundaries']!=48:raise ValueError('historical verification prerequisite')
  atomic('phase4a_status.json',{'phase':'supervised_support','verified_folds':0})
  result=support()
  atomic('phase4a_status.json',{'phase':'supervised_support_verified_pipeline_incomplete','verified_folds':len(result),'reason':'Integrated pilot, training orchestration, replay and downstream pipeline remain unimplemented.'})
  return
 summary=ROOT/'feature_summary.json'
 if summary.exists():
  validate_extractions();out=json.loads(summary.read_text())
  if out['status']!='provisional_features_constructed' or len(out['monthly'])!=49:raise ValueError('feature summary incomplete')
  code={name:sha(ROOT/'phase4a_runner/src'/name) for name in ('feature_stage4a.py','build_features4a.py','features4a.py','support4a.py')}
  for month,row in zip(MONTHS,out['monthly']):
   p=ROOT/'features'/f'{month}.npz';r=ROOT/'features'/f'{month}.json';receipt=json.loads(r.read_text())
   if row['month']!=month or receipt['status']!='pass' or sha(p)!=receipt['sha256'] or row['sha256']!=receipt['sha256'] or receipt['fingerprint']['code']!=code:raise ValueError('feature artifact mismatch '+month)
 else:out=run()
 from common_support4a import run as commoncheck
 from code_provenance4a import run as provenance
 from boundaries4a import run as boundary
 from historical4a import run as historical
 atomic('phase4a_status.json',{'phase':'boundary_and_historical_verification','fold_common_counts':out['fold_common_counts']})
 common=commoncheck();source=provenance();b=boundary();h=historical()
 from baseline4a import run as baseline
 from support_counts4a import run as support
 from scaler_parity4a import run as scalercheck
 from label_audit4a import run as labelaudit
 from inputcheck4a import run as inputcheck
 from gridcheck4a import run as gridcheck
 from control_pilot4a import run as controlpilot
 from p20_control_pilot4a import run as p20pilot
 # These are verification stages only; no training or production marker is created.
 base=baseline();sup=support();scalers=scalercheck();labels=labelaudit();numeric=inputcheck();grid=gridcheck();pilot=controlpilot();p20=p20pilot()
 atomic('phase4a_status.json',{'phase':'preproduction_integrity_gate','fold_common_counts':out['fold_common_counts'],'common_rows':common['common_rows'],'reused_code_verified':len(source['reused_code_sha256']),'historical_cells':len(h),'baseline_cells':len(base['records']),'boundaries':b['boundaries'],'support_folds':len(sup),'scaler_parity_folds':len(scalers),'label_audit_folds':len(labels['records']),'feature_samples':numeric['sampled_rows'],'grid_pilot':grid['status'],'native_control_pilot':pilot['status'],'p20_control_pilot':p20['status']})
 from orchestrator4a import run as production
 production()
if __name__=='__main__':main()
