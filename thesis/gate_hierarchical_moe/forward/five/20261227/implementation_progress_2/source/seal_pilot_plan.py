"""Prepare a hash-bound pilot draft; no feed or production service is started."""
import json,os,sys,time,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
import pilot_entry_five as entry
from five_pilot_plan import evaluate
def main():
 current=evaluate()
 if current['status']!='pilot_preflight_pass_pending_independent_review':raise ValueError('pilot prerequisites are incomplete: '+json.dumps(current['reasons'],sort_keys=True))
 base=ROOT/'pilot';base.mkdir(mode=0o700,parents=True,exist_ok=True)
 if any(p.is_dir() and (p/'draft.json').is_file() for p in base.iterdir()):raise ValueError('existing pilot draft requires resume, not duplication')
 folder=base/('five_'+time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())+'_'+uuid.uuid4().hex[:8]);folder.mkdir(mode=0o700)
 draft={'schema':'five_isolated_pilot_draft_v1','roster':list(entry.ROSTER),'source_sha256':{n:entry.sha(HERE/n) for n in entry.SOURCES},'receipt_sha256':{n:entry.sha(ROOT/n) for n in entry.RECEIPTS},'protocol_sha256':entry.sha(ROOT/'PROTOCOL.md'),'source_test_receipt_sha256':entry.sha(ROOT/'source_tests_v2_receipt.json'),'baseline_receipt_sha256':entry.sha(ROOT/'storage_baseline_receipt.json'),'drain_bytes':current['drain_bytes']+current['synthetic_own_operating_allowance_bytes']+current['unexplained_24h_allowance_bytes']+current['legacy_24h_allowance_bytes'],'scope':'isolated pilot only; no production enrollment'}
 entry.write_new(folder/'draft.json',draft);print(json.dumps({'status':'pilot_draft_created_not_launched','folder':str(folder)}),flush=True)
if __name__=='__main__':main()
