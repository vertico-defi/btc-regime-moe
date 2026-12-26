"""Seal Phase 6A science only after its complete validated evidence exists."""
import hashlib,json
from pathlib import Path
import production6a,scope6a,store6a
ROOT=Path(__file__).resolve().parents[2]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for x in iter(lambda:f.read(1048576),b''):h.update(x)
 return h.hexdigest()
def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 design,config=production6a.configuration();required={'pilot/INTEGRATED_VERIFIED.json':scope6a.status('pass_real_pilot_all_five_policies'),'pilot/RECOVERY_VERIFIED.json':scope6a.status('pass_real_fit_forecast_replay_recovery'),'pilot/STORAGE_BUDGET.json':scope6a.status('pass_measured_storage_budget'),'receipts/PRODUCTION_ACCOUNTS.json':scope6a.status('pass_45_new_annual_accounts'),'receipts/ACCOUNT_LOCK.json':scope6a.status('pass_all_45_accounts_locked'),'receipts/SCORING_VERIFIED.json':scope6a.status('pass_post_lock_scoring'),'receipts/SCORING_COMPLETENESS.json':scope6a.status('pass_all_registered_scoring_diagnostics'),'receipts/DIAGNOSTICS_COMPLETENESS.json':scope6a.status('pass_all_registered_expert_and_trade_diagnostics'),'receipts/POST_PRODUCTION_INSPECTION.json':scope6a.status('pass_post_production_inspection'),'receipts/REPORT_VISUAL_CHECK.json':scope6a.status('pass_rendered_figure_and_page_checks'),'review/REPORT_MANIFEST.json':scope6a.status('pass_report')}
 for name,status in required.items():
  p=ROOT/name
  if p.is_symlink() or not p.is_file() or json.loads(p.read_text()).get('status')!=status:raise ValueError('missing science evidence '+name)
 af=ROOT/'analysis/registered';df=ROOT/'diagnostics/aggregate';ab=json.loads((af/'binding.json').read_text());db=json.loads((df/'binding.json').read_text());analysis=store6a.verify(af,'phase6a_analysis','registered',ab);diag=store6a.verify(df,'phase6a_diagnostics','aggregate',db)
 if analysis is None or analysis.get('status')!=scope6a.status('pass_registered_paired_analysis') or diag is None or diag.get('status')!=scope6a.status('pass_aggregate_diagnostics') or ab.get('design_sha256')!=design or db.get('design_sha256')!=design:raise ValueError('analysis and diagnostics evidence')
 if len(analysis['annual'])!=45 or len(analysis['linked'])!=15 or len(analysis['intervals'])!=42 or len(diag['cells'])!=9 or len(diag['support_and_state'])!=3 or any(len(x['pairs'])!=7 or len(x['ablations'])!=5 for x in diag['cells']):raise ValueError('scientific inventory')
 report=json.loads((ROOT/'review/REPORT_MANIFEST.json').read_text());visual=json.loads((ROOT/'receipts/REPORT_VISUAL_CHECK.json').read_text())
 if visual.get('report_manifest_sha256')!=sha(ROOT/'review/REPORT_MANIFEST.json') or any(sha(ROOT/name)!=digest for name,digest in report['sha256'].items()):raise ValueError('report verification')
 evidence={name:sha(ROOT/name) for name in required};evidence.update({'analysis/registered/COMMIT.json':sha(af/'COMMIT.json'),'diagnostics/aggregate/COMMIT.json':sha(df/'COMMIT.json'),'analysis/predictive_detail/COMMIT.json':sha(ROOT/'analysis/predictive_detail/COMMIT.json'),'numeric/canonical/COMMIT.json':sha(ROOT/'numeric/canonical/COMMIT.json'),'numeric/scoring/COMMIT.json':sha(ROOT/'numeric/scoring/COMMIT.json')});value={'status':'pass_phase6a_synthetic_science' if scope6a.fixture(ROOT) else 'pass_phase6a_science','design_sha256':design,'config_sha256':config,'evidence_sha256':evidence,'inventory':{'folds':3,'inherited_hmm':3,'breakout_streams':9,'global_gains':18,'alpha':3,'local_slots_each':108,'annual_accounts':45,'linked_accounts':15,'daily_records':16440,'intervals':42},'scope':'synthetic_only; never real evidence' if scope6a.fixture(ROOT) else 'retrospective gross zero-cost research; archive and Git publication verified independently'};store6a.put_once(ROOT/'SCIENCE_COMPLETE.json',store6a.encode(value));return value
