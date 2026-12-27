"""Fail-closed prerequisites for an isolated 33-account public-feed pilot."""
import hashlib,json,math,shutil,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
from reference_roster import REFERENCE_SOURCE
from storage_monitor import protected_reserve

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def readj(path):return json.loads(path.read_text())
def sources():return {str(p.relative_to(ROOT)):sha(p) for p in sorted([*(ROOT/'src').glob('*.py'),*(ROOT/'tests').glob('*.py')])}
def expected_roster():return list(REFERENCE_SOURCE)+[f'6A.{p}.p20.e{s}' for s in (42,43,44) for p in ('G','GC','H','S','P')]

def check():
 protocol=ROOT/'PROTOCOL.md'
 if sha(protocol)!='b363bc9a98dfc789e6363192f6bbb02c0efc2d65601f743dc8e4af8a2f763c9a':raise ValueError('protocol identity mismatch')
 history_path=ROOT/'receipts/HISTORICAL_33_EVIDENCE.json';history=readj(history_path);roster=expected_roster()
 if history.get('status')!='pass_bounded_historical_subset_evidence_only' or history.get('roster')!=roster or history.get('code_sha256')!=sha(HERE/'historical_subset_evidence.py'):raise ValueError('historical subset evidence mismatch')
 for name,digest in history['receipt_sha256'].items():
  path=ROOT/'receipts'/name
  if path.parent!=ROOT/'receipts' or path.is_symlink() or sha(path)!=digest:raise ValueError('historical evidence changed')
 stress_path=ROOT/'receipts/PARTIAL_1000_STRESS_REVISED.json';audit_path=ROOT/'receipts/PARTIAL_REVISED_AUDIT.json';stress=readj(stress_path);audit=readj(audit_path)
 if stress.get('status')!='pass_revised_synthetic_stress_only' or stress.get('scope')!='synthetic_only' or stress.get('candidate_accounts')!=639 or stress.get('decision_count',0)<1000 or stress.get('on_time_decisions')!=stress.get('decision_count') or stress.get('decision_p99_ms',math.inf)>=75 or stress.get('decision_max_ms',math.inf)>=100 or stress.get('decision_over_100ms')!=0:raise ValueError('synthetic load evidence incomplete')
 if audit.get('status')!='pass_independent_synthetic_rehearsal_audit_only' or audit.get('stress_receipt_sha256')!=sha(stress_path) or audit.get('accounts')!=639 or audit.get('readiness_max_ms',100)>=100 or audit.get('sessions',0)<2:raise ValueError('independent synthetic audit incomplete')
 for name,digest in stress['source_sha256'].items():
  path=(ROOT/name).absolute()
  if ROOT not in path.parents or path.resolve()!=path or sha(path)!=digest:raise ValueError('load-tested source changed '+name)
 current=sources();matching=[]
 for path in (ROOT/'receipts').glob('OFFLINE_TESTS_*.json'):
  v=readj(path)
  log_name=v.get('log_name','')
  if v.get('status')=='pass_offline_tests_only' and v.get('source_sha256')==current and v.get('tests',0)>=46 and isinstance(log_name,str) and Path(log_name).name==log_name and sha(ROOT/'receipts'/log_name)==v['log_sha256']:matching.append(path)
 if not matching:raise ValueError('no source-bound passing offline test receipt for current implementation')
 production=readj(ROOT/'receipts/PRODUCTION_IMPLEMENTATION_TESTS.json')
 if production.get('status')!='pass_synthetic_connected_production_pipeline_only' or production.get('source_sha256')!=current or production.get('additive_cohort_recovery') is not True:raise ValueError('production pipeline and additive enrollment are not verified')
 tests=max(matching,key=lambda p:p.name);baseline_path=ROOT/'receipts/POST_REHEARSAL_DISK_BASELINE.json';baseline=readj(baseline_path);free=shutil.disk_usage(ROOT).free;reserve=protected_reserve()
 if baseline.get('status')!='post_rehearsal_disk_baseline_only' or baseline.get('duration_seconds',0)<1800 or baseline.get('samples',0)<50 or baseline.get('reserve_bytes')!=reserve:raise ValueError('post-rehearsal disk baseline incomplete')
 external=float(baseline['max_5min_extrapolated_bytes_per_day']);synthetic=float(stress['size_bytes_end'])/float(stress['simulated_seconds'])*86400;drain=max(256*1024**2,2*int(stress['size_bytes_peak_sampled']))
 if not all(math.isfinite(x) and x>=0 for x in (external,synthetic)) or free-reserve<drain+external+synthetic:raise ValueError('insufficient measured 24-hour pilot storage margin')
 return {'scope':'isolated_pilot_only','roster':roster,'protocol_sha256':sha(protocol),'sources_sha256':current,'historical_evidence_sha256':sha(history_path),'stress_receipt_sha256':sha(stress_path),'stress_audit_sha256':sha(audit_path),'tests_receipt_name':tests.name,'tests_receipt_sha256':sha(tests),'disk_baseline_sha256':sha(baseline_path),'prepilot_storage':{'free_bytes':free,'reserve_bytes':reserve,'drain_bytes':drain,'external_bytes_per_day':external,'synthetic_projected_bytes_per_day':synthetic},'limitations':['Eligibility applies only to the 18 same-feed reference labels and 15 Phase 6A labels in this pilot; other inventory is pending.','The synthetic fixture observed tick delays and guard pauses; a real pilot must independently establish uninterrupted feed, deadline behavior, resource protection and recovery.','Synthetic storage extrapolation cannot certify production runway.']}

if __name__=='__main__':
 try:
  plan=check();print(json.dumps({'status':'pilot_prerequisites_pass_only','accounts':len(plan['roster']),'prepilot_storage':plan['prepilot_storage']}))
 except (OSError,ValueError,TypeError,KeyError) as exc:raise SystemExit('PILOT_BLOCKED: '+str(exc))
