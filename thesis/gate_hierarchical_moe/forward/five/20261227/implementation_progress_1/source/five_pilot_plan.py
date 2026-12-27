"""Fail-closed preflight; this module never starts a feed or a service."""
import hashlib,json,math,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OLD=ROOT.parent/'gate_moe_forward_expanded';GIB=1024**3
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(name):
 path=ROOT/name
 if path.is_symlink() or not path.is_file():raise ValueError('missing '+name)
 return json.loads(path.read_text())
def evaluate():
 checks={};reasons={};receipt_names=('sample_parity_receipt.json','edge_parity_receipt.json','hmm_evidence_receipt.json','five_stress_receipt.json','five_realtime_receipt.json','source_tests_v2_receipt.json','pilot_entry_tests_receipt.json','targeted_cases_receipt.json','storage_baseline_receipt.json')
 docs={}
 for name in receipt_names:
  try:docs[name]=load(name)
  except (OSError,ValueError,TypeError) as e:reasons[name]=str(e)
 tests=docs.get('source_tests_v2_receipt.json',{});sources=tests.get('source_sha256',{});changed=[]
 for key,digest in sources.items():
  group,_,name=key.partition('/');base=ROOT/'src' if group=='local' else OLD/'src' if group=='inherited' else None
  if base is None or '/' in name or not (base/name).is_file() or sha(base/name)!=digest:changed.append(key)
 checks['source_bound_tests']=tests.get('status')=='pass_source_bound_isolated_tests_only' and bool(sources) and not changed
 entry=docs.get('pilot_entry_tests_receipt.json',{});checks['pilot_entry_tests']=entry.get('status')=='pass_pilot_entry_tests_only' and entry.get('source_sha256')=={n:sha(ROOT/'src'/n) for n in ('five_pilot_plan.py','pilot_entry_five.py','test_pilot_entry.py')}
 current=sha(ROOT/'src/five_models.py')
 sample=docs.get('sample_parity_receipt.json',{});edge=docs.get('edge_parity_receipt.json',{});hmm=docs.get('hmm_evidence_receipt.json',{})
 checks['distributed_parity']=sample.get('status')=='pass_sampled_five_parity_only' and sample.get('origins',0)>=96 and sample.get('call_mismatches')==0 and sample.get('source_sha256')==current
 checks['threshold_parity']=edge.get('status')=='pass_targeted_five_parity_only' and edge.get('call_mismatches')==0 and edge.get('source_sha256')==current
 checks['hmm_causal_evidence']=hmm.get('status')=='pass_reused_causal_hmm_evidence_only' and hmm.get('adapter_sha256')==current
 targets=docs.get('targeted_cases_receipt.json',{});checks['targeted_gap_l1_state_and_masks']=targets.get('status')=='pass_independent_five_targeted_cases' and targets.get('source_sha256')==current
 stress=docs.get('five_stress_receipt.json',{});checks['accelerated_five_stress']=stress.get('status')=='pass_accelerated_five_synthetic_only' and stress.get('decisions',0)>=1000 and stress.get('bad_decisions')==0 and stress.get('p99_ms',math.inf)<75 and stress.get('max_ms',math.inf)<100 and stress.get('source_sha256',{}).get('five_models.py')==current
 paced=docs.get('five_realtime_receipt.json',{});actions=paced.get('actions',[]);checks['paced_synthetic']=paced.get('status')=='pass_synthetic_realtime_only' and paced.get('late_slots')==0 and len(actions)>=3 and all(a.get('on_time') and a.get('predictions')==5 for a in actions)
 baseline=docs.get('storage_baseline_receipt.json',{});checks['filesystem_baseline']=baseline.get('status')=='pass_metadata_baseline_not_pilot_authorization' and baseline.get('duration_seconds',0)>=1800 and baseline.get('samples',0)>=50
 reserve=20*GIB;free=shutil.disk_usage(ROOT).free;drain=max(256*1024**2,2*stress.get('peak_sampled_file_sizes_bytes',{}).get('paper.sqlite3-wal',0));own=GIB
 unexplained=max(0,baseline.get('unexplained_net_bytes',0));duration=baseline.get('duration_seconds',0);other=math.ceil(2*unexplained*86400/duration) if duration else None
 required=reserve+drain+own+other if other is not None else None
 checks['24_hour_operating_margin']=required is not None and free>=required
 if not checks['targeted_gap_l1_state_and_masks']:reasons['targeted_gap_l1_state_and_masks']='Independent historical gap, L1, state-transition and eligibility cases are not yet certified.'
 if not checks['filesystem_baseline']:reasons['filesystem_baseline']='The guarded 30-minute post-cleanup metadata baseline has not completed.'
 if required is None:reasons['24_hour_operating_margin']='Cannot compute a measured allowance before baseline completion.'
 elif free<required:reasons['24_hour_operating_margin']='Free space is below the preliminary reserve plus measured allowance and drain buffer.'
 return {'status':'pilot_preflight_not_passed' if not all(checks.values()) else 'pilot_preflight_pass_pending_independent_review','checks':checks,'reasons':reasons,'source_changes':changed,'free_bytes':free,'reserve_bytes':reserve,'synthetic_own_operating_allowance_bytes':own,'drain_bytes':drain,'unexplained_24h_allowance_bytes':other,'required_free_bytes':required,'shortfall_bytes':None if required is None else max(0,required-free),'limitations':['This report does not launch a pilot.','The synthetic 1 GiB/day own-workload floor and twice the measured net unexplained rate are conservative engineering assumptions, not a proven upper bound.','Thirty minutes can miss bursts or offsetting activity; the original protection remains in force.']}
if __name__=='__main__':print(json.dumps(evaluate(),indent=2,sort_keys=True))
