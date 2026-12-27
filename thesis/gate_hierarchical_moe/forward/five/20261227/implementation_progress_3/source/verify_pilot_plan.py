"""Independently verify and seal a draft for the isolated pilot only."""
import json,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
import pilot_entry_five as entry
from five_pilot_plan import evaluate
def main():
 if len(sys.argv)!=2:raise ValueError('pilot draft directory required')
 folder=entry.safe_folder(sys.argv[1]);draft_path=folder/'draft.json'
 if draft_path.is_symlink() or not draft_path.is_file():raise ValueError('missing pilot draft')
 draft=json.loads(draft_path.read_text());current=evaluate()
 if current['status']!='pilot_preflight_pass_pending_independent_review' or not all(current['checks'].values()):raise ValueError('pilot prerequisites changed')
 if draft.get('schema')!='five_isolated_pilot_draft_v1' or draft.get('roster')!=list(entry.ROSTER):raise ValueError('draft roster mismatch')
 if draft.get('source_sha256')!={n:entry.sha(HERE/n) for n in entry.SOURCES} or draft.get('receipt_sha256')!={n:entry.sha(ROOT/n) for n in entry.RECEIPTS}:raise ValueError('draft source or receipt binding mismatch')
 if draft.get('protocol_sha256')!=entry.sha(ROOT/'PROTOCOL.md') or draft.get('source_test_receipt_sha256')!=entry.sha(ROOT/'source_tests_v2_receipt.json') or draft.get('baseline_receipt_sha256')!=entry.sha(ROOT/'storage_baseline_receipt.json'):raise ValueError('draft protocol binding mismatch')
 stress=json.loads((ROOT/'five_stress_receipt.json').read_text());paced=json.loads((ROOT/'five_realtime_receipt.json').read_text());sample=json.loads((ROOT/'sample_parity_receipt.json').read_text());cases=json.loads((ROOT/'targeted_cases_receipt.json').read_text())
 if stress['decisions']<1000 or stress['bad_decisions']!=0 or stress['p99_ms']>=75 or stress['max_ms']>=100 or paced['late_slots']!=0 or len(paced['actions'])<3 or sample['origins']<96 or cases['common_clock_gap_boundaries']<1 or cases['l1_extreme_selections']<96:raise ValueError('independent scientific counts or timing mismatch')
 minimum=current['drain_bytes']+current['synthetic_own_operating_allowance_bytes']+current['unexplained_24h_allowance_bytes']+current['legacy_24h_allowance_bytes']
 if type(draft.get('drain_bytes')) is not int or draft['drain_bytes']<minimum or current['free_bytes']<current['reserve_bytes']+draft['drain_bytes']:raise ValueError('independent disk calculation failed')
 plan=dict(draft,status='independently_verified_isolated_pilot_plan',draft_sha256=entry.sha(draft_path));entry.write_new(folder/'plan.json',plan)
 print(json.dumps({'status':'isolated_pilot_plan_verified_not_launched','folder':str(folder),'plan_sha256':entry.sha(folder/'plan.json')}),flush=True)
if __name__=='__main__':main()
