"""Independently verify the local metadata baseline; never approve launch."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
receipt=ROOT/'storage_baseline_receipt.json';r=json.loads(receipt.read_text());log=Path(r['log']).absolute()
if log.parent!=ROOT/'logs' or log.is_symlink() or log.resolve()!=log or r['status']!='pass_metadata_baseline_not_pilot_authorization':raise ValueError('unsafe baseline evidence')
if sha(ROOT/'src/storage_baseline.py')!=r['source_sha256']:raise ValueError('baseline source changed')
rows=[json.loads(line) for line in log.read_text().splitlines()];a,b=rows[0],rows[-1]
if len(rows)!=r['samples'] or len(rows)<50 or b['elapsed_seconds']<1800 or b['elapsed_seconds']!=r['duration_seconds']:raise ValueError('baseline clock or count mismatch')
gaps=[y['elapsed_seconds']-x['elapsed_seconds'] for x,y in zip(rows,rows[1:])]
if any(g<=0 for g in gaps):raise ValueError('nonmonotone sample times')
own=b['five_workspace_allocated_bytes']-a['five_workspace_allocated_bytes'];legacy=sum(b['legacy_journal_allocated_bytes'].values())-sum(a['legacy_journal_allocated_bytes'].values());outside=a['free_bytes']-b['free_bytes']-own-legacy
if (own,legacy,outside,a['free_bytes'],b['free_bytes'])!=(r['workspace_net_bytes'],r['legacy_journal_net_bytes'],r['unexplained_net_bytes'],r['free_first'],r['free_last']):raise ValueError('independent baseline accounting mismatch')
if max(gaps)>90:raise ValueError('baseline has a sampling gap over 90 seconds')
out={'status':'pass_independent_metadata_baseline_audit_only','receipt_sha256':sha(receipt),'log_sha256':sha(log),'samples':len(rows),'max_sampling_gap_seconds':max(gaps),'unexplained_net_bytes':outside,'limitations':['Does not establish a safe 24-hour upper bound or identify unrelated processes.','Net releases can offset allocations and short-lived WAL peaks can be missed.']}
with (ROOT/'storage_baseline_audit.json').open('x') as f:json.dump(out,f,indent=2)
print(json.dumps(out),flush=True)
