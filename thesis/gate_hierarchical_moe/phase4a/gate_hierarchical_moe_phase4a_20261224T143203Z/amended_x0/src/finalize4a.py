"""Strict completion gates; no receipt is created when any evidence is absent."""
import json,os
from inputs4a import ROOT,EX
from feature_stage4a import sha,atomic
from training4a import design
from evaluation4a import _cell
from forecast_stage4a import marker_hashes,stream_hashes
from publish4a import final_audit
from archive4a import check_zip,NAME

REQUIRED_FIGURES=('coverage.pdf','feature_drift.pdf','support.pdf','expert_correlation.pdf','gating.pdf','disagreement.pdf','calibration.pdf','fills.pdf','exposure.pdf','wealth.pdf','drawdown.pdf','annual_metrics.pdf','intervals.pdf','diagram.pdf','timeline.pdf')

def _status(name):
 p=ROOT/name
 if not p.is_file():raise RuntimeError('missing completion prerequisite '+name)
 return json.loads(p.read_text())

def science():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('science audit requires guard')
 d,dh=design();cfg=ROOT/'CONFIG_FROZEN.json';pilot=ROOT/'pilot/INTEGRATED_VERIFIED.json';c=_status('CONFIG_FROZEN.json');p=_status('pilot/INTEGRATED_VERIFIED.json')
 if c.get('design_sha256')!=dh or c.get('pilot_sha256')!=sha(pilot) or p.get('status')!='pass' or p.get('canonical_accounts')!=22 or len(p.get('aliases',{}))!=2:raise ValueError('integrated pilot identity')
 recovery=p.get('recovery',{})
 if set(recovery)!={'extraction','expert_fit','neural_gate_fit','account_replay'} or any(x.get('status')!='pass' for x in recovery.values()):raise ValueError('incomplete real-data recovery tests')
 synthetic=_status('synthetic_verification.json');offline=_status('offline_fixture_verification.json')
 if synthetic.get('status')!='pass' or offline.get('status')!='pass' or synthetic.get('code_sha256')!=d['code_sha256'] or offline.get('code_sha256')!=d['code_sha256'] or sha(ROOT/'logs/offline_fixture.log')!=offline.get('log_sha256'):raise ValueError('synthetic or isolated review fixture does not match frozen code')
 for name in ('extraction_authentication.json','common_support_identity.json','feature_boundaries.json','historical_forecast_parity.json','historical_scaler_parity.json','full_baseline_context.json','supervised_support.json','feature_numerical_check.json','grid_reader_pilot.json','historical_control_pilot.json','historical_p20_control_pilot.json','code_provenance.json'):
  status=_status(name).get('status')
  if status not in ('pass','authenticated'):raise ValueError('unverified prerequisite '+name)
 label=_status('label_audit.json')
 if label.get('status')!='pass' or d.get('label_audit_sha256')!=sha(ROOT/'label_audit.json') or len(label.get('records',[]))!=3 or any(v.get('checked',0)<256 for v in label['records']):raise ValueError('independent label verification incomplete')
 for name in ('feature_diagnostics.json','model_diagnostics.json'):
  if _status('review/diagnostics/'+name).get('status')!='pass':raise ValueError('missing diagnostic family '+name)
 figures=ROOT/'review/figures'
 if any(not (figures/name).is_file() for name in REQUIRED_FIGURES):raise ValueError('required figure inventory incomplete')
 evaluation=_status('evaluation_intermediate.json');report=_status('report_intermediate.json')
 if evaluation.get('status')!='pass_intermediate' or report.get('status')!='pass_intermediate':raise ValueError('evaluation or report not verified')
 if (evaluation.get('annual_canonical'),evaluation.get('linked_canonical'),evaluation.get('daily_canonical'),evaluation.get('contrasts'),evaluation.get('intervals'))!=(198,66,72336,44,132):raise ValueError('evaluation counts')
 for name,h in evaluation['tables'].items():
  if sha(ROOT/'review/tables'/name)!=h:raise ValueError('evaluation table changed')
 for name,h in report['files'].items():
  if sha(ROOT/'review'/name)!=h:raise ValueError('report artifact changed')
 models=calibrations=0
 evidence=('PROTOCOL.md','extraction_authentication.json','common_support_identity.json','feature_summary.json','feature_boundaries.json','historical_forecast_parity.json','historical_scaler_parity.json','full_baseline_context.json','supervised_support.json','feature_numerical_check.json','grid_reader_pilot.json','historical_control_pilot.json','historical_p20_control_pilot.json','code_provenance.json','label_audit.json','evaluation_intermediate.json','report_intermediate.json','synthetic_verification.json','offline_fixture_verification.json','review/diagnostics/feature_diagnostics.json','review/diagnostics/model_diagnostics.json')
 if sha(ROOT/'PROTOCOL.md')!='8f422d91eca742caee652eab42391f29339bf7aa746b5eb6b391c3319c01b664':raise ValueError('protocol identity')
 from x0_adopt4a import verify_all_adoptions
 from forecast_stage4a import verify_x0_forecast
 evidence+=('DESIGN_FROZEN.json','CODE_MANIFEST.json','x0_fit_adoption_audit.json','x0_amendment_proposal.json','x0_amendment_seal.json')
 provenance=verify_all_adoptions(ROOT)
 files={name:sha(ROOT/name) for name in evidence}
 files.update({f'review/figures/{name}':sha(figures/name) for name in REQUIRED_FIGURES})
 files.update({f'review/{name}':sha(ROOT/'review'/name) for name in report['files']})
 for fold in (1,2,3):
  for seed in (42,43,44):
   refs=marker_hashes(fold,seed)
   if len(refs)!=20:raise ValueError('selected model key count')
   models+=len(refs);_cell(fold,seed,dh)
   root=ROOT/f'forecasts/fold{fold}_seed{seed}';mark=_status(f'forecasts/fold{fold}_seed{seed}/COMMIT.json')
   if mark.get('status')!='pass' or mark['spec']['model_commits']!=refs or mark['spec']['design_sha256']!=dh or mark['E_labels_accessed'] is not False or mark['fixed_alias']!={'X2|F':'X1|F'} or sha(root/'E.npz')!=mark['E_sha256'] or sha(root/'calibration.json')!=mark['calibration_sha256']:raise ValueError('forecast or calibration integrity')
   if mark['spec'].get('expert_stream_commits')!=stream_hashes(fold,seed,dh,mark['spec']['scaler_sha256']):raise ValueError('expert stream integrity')
   cal=json.loads((root/'calibration.json').read_text())
   if len(cal['records'])!=12 or cal['records']['X2|F']!=cal['records']['X1|F'] or cal['alias']!={'X2|F':'X1|F'}:raise ValueError('calibration alias mismatch')
   verify_x0_forecast(fold,seed,mark,root)
   calibrations+=11
   diag=ROOT/f'review/diagnostics/fold{fold}_seed{seed}.json';dm=_status(f'review/diagnostics/fold{fold}_seed{seed}_COMMIT.json')
   if sha(diag)!=dm['sha256'] or dm.get('status')!='pass_intermediate':raise ValueError('diagnostic commit mismatch')
   dv=json.loads(diag.read_text())
   if not all(name in dv for name in ('prediction','expert_prediction','reliability','gating','gate_context','diversity','trade_summary','matching')):raise ValueError('diagnostic inventory incomplete')
   for name in (f'cells/fold{fold}_seed{seed}/COMMIT.json',f'forecasts/fold{fold}_seed{seed}/COMMIT.json',f'review/diagnostics/fold{fold}_seed{seed}.json'):files[name]=sha(ROOT/name)
 if models!=180 or calibrations!=99:raise ValueError('model or calibration count')
 counts={'forecast_cells':9,'banks':27,'experts':108,'gates':72,'calibrations':99,'annual_canonical':198,'annual_aliases':18,'linked_canonical':66,'daily_canonical':72336,'contrasts':44,'intervals':132}
 details={'design_sha256':dh,'original_design_sha256':d['predecessor_design_sha256'],
          'verification':'exact full-clock X0 references and C calibrations',
          'cells':9,'calibrations_compared':27,**provenance,
          'newly_fitted':models-provenance['adopted'],'superseded':['fold1_seed42/X0/A','fold1_seed42/X0/N']}
 atomic('review/diagnostics/x0_lineage.json',details)
 files['review/diagnostics/x0_lineage.json']=sha(ROOT/'review/diagnostics/x0_lineage.json')
 result={'status':'pass','design_sha256':dh,'config_sha256':sha(cfg),'pilot_sha256':sha(pilot),'counts':counts,'files':files}
 atomic('SCIENCE_COMPLETE.json',result);return result

def complete():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('completion audit requires guard')
 from x0_adopt4a import verify_all_adoptions
 design();verify_all_adoptions(ROOT)
 sc=_status('SCIENCE_COMPLETE.json');ar=_status('ARCHIVE_VERIFIED.json')
 if sc.get('status')!='pass' or ar.get('status')!='pass' or ar.get('science_sha256')!=sha(ROOT/'SCIENCE_COMPLETE.json') or sha(ROOT/NAME)!=ar['sha256'] or check_zip(ROOT/NAME)!=ar['members']:raise ValueError('scientific or archive verification')
 if sha(ROOT/'DESIGN_FROZEN.json')!=sc['design_sha256'] or sha(ROOT/'CONFIG_FROZEN.json')!=sc['config_sha256'] or sha(ROOT/'pilot/INTEGRATED_VERIFIED.json')!=sc['pilot_sha256']:raise ValueError('scientific prerequisites changed')
 for name,want in sc['files'].items():
  p=ROOT/name
  if p.is_symlink() or not p.resolve().is_relative_to(ROOT.resolve()) or sha(p)!=want:raise ValueError('scientific artifact changed '+name)
 git=final_audit();atomic('GITHUB_VERIFIED.json',git)
 from guard_evidence4a import capture
 guard=capture(ROOT,EX)
 result={'status':'PHASE4A_COMPLETE','science':sha(ROOT/'SCIENCE_COMPLETE.json'),'archive':sha(ROOT/'ARCHIVE_VERIFIED.json'),'github':sha(ROOT/'GITHUB_VERIFIED.json'),'guard':guard}
 atomic('PHASE4A_COMPLETE.json',result);return result
