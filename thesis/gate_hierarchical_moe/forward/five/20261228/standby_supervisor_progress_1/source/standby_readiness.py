"""Fail-closed prerequisite checks for a data-only standby; no side effects."""
import hashlib,json,re,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
from five_pilot_plan import evaluate
SUITE='PRODUCTION_CANDIDATE_SUITE_fixture.json'
REQUIRED_TESTS={'test_production_journal.py','test_production_views.py','test_production_recovery.py','test_production_integration.py','test_standby_clock.py','test_standby_recorder.py','test_standby_worker.py','test_standby_readiness.py','test_standby_supervisor.py','test_handover_contract.py','test_legacy_boundary_check.py'}
REQUIRED_SOURCE={'production_journal.py','production_cohort_journal.py','production_views.py','production_cli.py','production_recovery.py','standby_clock.py','standby_recorder.py','standby_worker.py','standby_readiness.py','standby_entry.py','standby_supervisor.py','handover_contract.py','legacy_boundary_check.py'}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def publisher_state():
 p=subprocess.run(['systemctl','--user','show','solana-research-publisher.service','-p','ActiveState','-p','MainPID'],capture_output=True,text=True,timeout=3)
 if p.returncode:raise ValueError('publisher state unavailable')
 return dict(x.split('=',1) for x in p.stdout.splitlines() if '=' in x)
def inspect(root=ROOT,preflight=None,publisher=None):
 root=Path(root);checks={};reasons={}
 try:
  checks['candidate_synthetic_suite']=False;expected=set(REQUIRED_TESTS)
  for suite_path in root.glob('PRODUCTION_CANDIDATE_SUITE_*.json'):
   if suite_path.is_symlink():continue
   suite=json.loads(suite_path.read_text());tested=suite['tests'];source=suite['source_sha256']
   valid=suite.get('status')=='pass_synthetic_candidate_suite_only' and {x['test'] for x in tested}==expected and len(tested)==len(expected) and all(x.get('returncode')==0 for x in tested) and all('/' not in k and (root/'src'/k).is_file() and sha(root/'src'/k)==v for k,v in source.items()) and expected|REQUIRED_SOURCE==set(source)
   if valid:checks['candidate_synthetic_suite']=True;break
 except (OSError,ValueError,KeyError,TypeError):checks['candidate_synthetic_suite']=False
 try:
  state=json.loads((root/'pilot/supervisor.json').read_text());folder=Path(state['folder']).absolute();ids=state.get('completed_sessions',[])
  if folder.parent!=root/'pilot' or folder.resolve()!=folder or folder.is_symlink() or state.get('worker_pid') is not None or len(ids)!=2 or len(set(ids))!=2:raise ValueError('pilot state or folder invalid')
  r=json.loads((folder/'PILOT_RECOVERY_INDEPENDENT.json').read_text());files=r['receipt_sha256'];expected={f'assessment_{x}.json' for x in ids}|{'DASHBOARD_ISOLATION.json'}
  checks['pilot_independent_recovery']=state.get('status')=='pilot_reconstruction_complete_independent_oracle_and_production_pending' and r.get('status')=='pass_pilot_recovery_evidence_only' and r.get('session_count')==2 and r.get('worker_exit_and_locks_verified') is True and set(files)==expected and all(re.fullmatch(r'[A-Za-z0-9_.-]+',n) and (folder/n).is_file() and not (folder/n).is_symlink() and sha(folder/n)==v for n,v in files.items())
 except (OSError,ValueError,KeyError,TypeError):checks['pilot_independent_recovery']=False
 try:
  p=(evaluate() if preflight is None else preflight());checks['unchanged_capacity_and_source_preflight']=p.get('status')=='pilot_preflight_pass_pending_independent_review' and all(p.get('checks',{}).values())
 except (OSError,ValueError,KeyError,TypeError):checks['unchanged_capacity_and_source_preflight']=False
 try:
  x=(publisher_state() if publisher is None else publisher());checks['legacy_publisher_active']=x.get('ActiveState')=='active' and int(x.get('MainPID','0'))>0
 except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError):checks['legacy_publisher_active']=False
 for key,value in checks.items():
  if not value:reasons[key]='Required data-only standby prerequisite has not passed.'
 return {'status':'standby_prerequisites_pass_only' if checks and all(checks.values()) else 'standby_not_ready','checks':checks,'reasons':reasons,'limitations':['Does not authorize retirement, account enrollment, publisher migration or production trading.','The live resource guard must also pass immediately before and throughout standby.']}
if __name__=='__main__':print(json.dumps(inspect(),indent=2),flush=True)
