"""Seal verified Phase 5C scientific evidence independently of publication."""
import json
from pathlib import Path
import freeze5c,parent_audit5c as auth,production5c,scope5c,store5c
def run(root,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('physical resource guard required')
 design=freeze5c.verify(root);config_sha=production5c.config(root,design)
 required={'pilot/INTEGRATED_VERIFIED.json':'pass_integrated_real_pilot','pilot/RECOVERY_VERIFIED.json':'pass_real_pilot_recovery','pilot/STORAGE_BUDGET.json':'pass_pilot_measured_storage_budget','receipts/PRODUCTION_ACCOUNTS.json':'pass_three_new_accounts','receipts/ACCOUNT_LOCK.json':'pass_all_account_lock','receipts/SCORING_VERIFIED.json':'pass_post_lock_scoring','receipts/INSPECTION_POST_PRODUCTION.json':'pass_post_production_inspection','receipts/POSITIVE_CONTROLS.json':'pass_inherited_statistical_positive_controls','receipts/TRADE_POSITIVE_CONTROLS.json':'pass_inherited_2025_trade_positive_controls','review/REPORT_MANIFEST.json':'pass_report'}
 for name,status in required.items():
  p=root/name
  if p.is_symlink() or not p.is_file() or json.loads(p.read_text()).get('status')!=status:raise ValueError('missing science evidence: '+name)
 analysis_folder=root/'analysis/registered';ab=json.loads((analysis_folder/'binding.json').read_text());analysis=store5c.verify(analysis_folder,'phase5c_analysis','registered',ab);diag_folder=root/'diagnostics/aggregate';db=json.loads((diag_folder/'binding.json').read_text());diag=store5c.verify(diag_folder,'phase5c_diagnostics','aggregate',db)
 if analysis is None or analysis.get('status')!='pass_paired_analysis' or diag is None or diag.get('status')!='pass_diagnostics' or ab.get('design_sha256')!=design or db.get('design_sha256')!=design:raise ValueError('analysis evidence')
 if len(analysis['annual'])!=27 or len(analysis['linked'])!=9 or len(analysis['intervals'])!=36 or len(diag['cells'])!=3:raise ValueError('analysis inventory')
 report=json.loads((root/'review/REPORT_MANIFEST.json').read_text())
 for name in report['files']:
  p=root/name
  if p.is_symlink() or not p.is_file() or report['sha256'].get(name)!=auth.sha(p):raise ValueError('report file changed: '+name)
 for folder in ('numeric/canonical','numeric/scoring'):
  p=root/folder;b=json.loads((p/'binding.json').read_text());kind='phase5c_canonical' if folder.endswith('canonical') else 'phase5c_scoring';key='canonical' if folder.endswith('canonical') else 'scoring'
  if store5c.verify_arrays(p,kind,key,b) is None or b.get('design_sha256')!=design or b.get('config_sha256')!=config_sha:raise ValueError('numeric evidence changed')
 evidence={name:auth.sha(root/name) for name in required};evidence.update({'analysis/registered/COMMIT.json':auth.sha(analysis_folder/'COMMIT.json'),'diagnostics/aggregate/COMMIT.json':auth.sha(diag_folder/'COMMIT.json'),'numeric/canonical/COMMIT.json':auth.sha(root/'numeric/canonical/COMMIT.json'),'numeric/scoring/COMMIT.json':auth.sha(root/'numeric/scoring/COMMIT.json')})
 fixture=scope5c.fixture(root);result={'status':'pass_phase5c_synthetic_science' if fixture else 'pass_phase5c_science','design_sha256':design,'config_sha256':config_sha,'inventory':{'inherited_accounts':18,'new_accounts':3,'aliases':6,'annual_rows':27,'linked_paths':9,'logical_daily_rows':9864,'intervals':36,'new_fits':0,'new_calibrations':0},'evidence_sha256':evidence,'scope':'synthetic_only; never production evidence' if fixture else 'retrospective gross zero-cost research; independent archive and publication remain separate'};store5c.put_once(root/'SCIENCE_COMPLETE.json',store5c.encode(result));return result
