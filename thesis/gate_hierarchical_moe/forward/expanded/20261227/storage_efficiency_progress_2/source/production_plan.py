"""Fail-closed production prerequisites; no writer or service is started here."""
import hashlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));from pilot_plan import check as pilot_prerequisites
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()
def readj(p):return json.loads(p.read_text())
def check(folder):
 folder=Path(folder).absolute();base=ROOT/'pilot'
 if base not in folder.parents or folder.resolve()!=folder or folder.parent!=base:raise ValueError('invalid pilot folder')
 current=pilot_prerequisites();plan_path=folder/'plan.json';plan=readj(plan_path)
 for key in ('scope','roster','protocol_sha256','sources_sha256','historical_evidence_sha256','stress_receipt_sha256','stress_audit_sha256','disk_baseline_sha256'):
  if plan[key]!=current[key]:raise ValueError('pilot plan no longer matches current prerequisites: '+key)
 assessment_path=folder/'PILOT_LOCAL_ASSESSMENT.json';a=readj(assessment_path)
 if a.get('status')!='pilot_local_journal_and_protection_checks_pass' or a.get('sessions',0)<2 or a.get('distinct_processes',0)<2 or a['replay']['accounts']!=len(plan['roster']) or a['replay']['on_time_batches']<3 or a['feed']['max_consecutive_valid_slots']<601 or not a['storage']['measurement_sufficient'] or not a['storage']['margin_24h']:raise ValueError('pilot local verification incomplete')
 for name,digest in a['evidence_sha256'].items():
  path=folder/name
  if path.parent!=folder or path.is_symlink() or not path.is_file() or sha(path)!=digest:raise ValueError('pilot evidence changed: '+name)
 if (folder/'paper.sqlite3-wal').exists() and 'paper.sqlite3-wal' not in a['evidence_sha256']:raise ValueError('unbound pilot WAL')
 for name,digest in a['assessment_code_sha256'].items():
  path=HERE/name
  if path.parent!=HERE or path.is_symlink() or sha(path)!=digest:raise ValueError('pilot assessor code changed')
 dashboard_path=folder/'DASHBOARD_ISOLATION.json';dashboard=readj(dashboard_path)
 if dashboard.get('status')!='pass_pilot_dashboard_isolation_only' or dashboard.get('plan_sha256')!=sha(plan_path) or dashboard.get('viewer_sha256')!=sha(HERE/'dashboard_tui.py') or dashboard.get('after_slot_ms',0)<=dashboard.get('before_slot_ms',0) or len(set(dashboard.get('viewer_pids',[])))!=2:raise ValueError('pilot dashboard isolation incomplete')
 return {'scope':'prospective_partial_cohort_plan_only','roster':plan['roster'],'source_sha256':current['sources_sha256'],'pilot_plan_sha256':sha(plan_path),'pilot_assessment_sha256':sha(assessment_path),'pilot_dashboard_sha256':sha(dashboard_path),'historical_evidence_sha256':current['historical_evidence_sha256'],'storage':a['storage'],'limitations':['Other named policies and additional source inventories remain pending.','This plan alone does not start a service or certify production inference.']}
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('usage: production_plan.py PILOT_DIRECTORY')
 try:
  result=check(sys.argv[1]);print(json.dumps({'status':'production_plan_prerequisites_pass_only','accounts':len(result['roster'])}))
 except (OSError,ValueError,TypeError,KeyError) as exc:raise SystemExit('PRODUCTION_BLOCKED: '+str(exc))
