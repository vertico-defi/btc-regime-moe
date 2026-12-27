"""Wait for the existing long baseline and audit it without authorizing launch."""
import hashlib,json,math,os,shutil,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from storage_allowance import estimate
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def checked(kind,minimum):
 suffix='_long' if kind=='long' else ''
 p=ROOT/('storage_baseline'+suffix+'_receipt.json'); r=json.loads(p.read_text());log=Path(r['log'])
 if log.parent!=ROOT/'logs' or log.is_symlink() or log.resolve()!=log or r['status']!='pass_metadata_baseline_not_pilot_authorization':raise ValueError('invalid receipt binding '+kind)
 if digest(ROOT/'src'/('storage_baseline'+suffix+'.py'))!=r['source_sha256']:raise ValueError('source hash mismatch '+kind)
 rows=[json.loads(line) for line in log.read_text().splitlines()];a,b=rows[0],rows[-1]
 if len(rows)!=r['samples'] or len(rows)<minimum or b['elapsed_seconds']!=r['duration_seconds'] or b['elapsed_seconds']<(7200 if kind=='long' else 1800):raise ValueError('duration or sample mismatch '+kind)
 gaps=[y['elapsed_seconds']-x['elapsed_seconds'] for x,y in zip(rows,rows[1:])]
 if any(g<=0 for g in gaps) or max(gaps)>90:raise ValueError('sampling gap invalid '+kind)
 own=b['five_workspace_allocated_bytes']-a['five_workspace_allocated_bytes'];old=sum(b['legacy_journal_allocated_bytes'].values())-sum(a['legacy_journal_allocated_bytes'].values());residual=a['free_bytes']-b['free_bytes']-own-old
 if (own,old,residual,a['free_bytes'],b['free_bytes'])!=(r['workspace_net_bytes'],r['legacy_journal_net_bytes'],r['unexplained_net_bytes'],r['free_first'],r['free_last']):raise ValueError('accounting mismatch '+kind)
 return {'duration_seconds':r['duration_seconds'],'samples':len(rows),'max_gap_seconds':max(gaps),'own_net_bytes':own,'legacy_net_bytes':old,'unexplained_net_bytes':residual,'receipt_sha256':digest(p),'log_sha256':digest(log),'estimate':estimate(rows)}
while not (ROOT/'storage_baseline_long_receipt.json').is_file():time.sleep(30)
short=checked('short',50);long=checked('long',200);G=1024**3
current=json.loads((ROOT/'pilot/supervisor.json').read_text()); stress=json.loads((ROOT/'five_stress_receipt.json').read_text());drain=max(256*1024**2,2*stress.get('peak_sampled_file_sizes_bytes',{}).get('paper.sqlite3-wal',0));own=G;reserve=20*G
def budget(a):return reserve+drain+own+a['estimate']['unexplained_24h_allowance_bytes']+a['estimate']['legacy_24h_allowance_bytes']
free=shutil.disk_usage(ROOT).free
result={'status':'audited_measurements_not_launch_authorization','short':short,'long':long,'budget_bytes':{'short':budget(short),'long':budget(long),'conservative_larger_of_two':max(budget(short),budget(long)),'protected_reserve':reserve,'successor':own,'temporary_wal_drain_combined':drain,'current_free':free},'original_pilot_required_free_bytes':current.get('required_free_bytes'),'limitations':['No running guard or pilot configuration was changed.','Two hours and a rolling p90 do not prove a 24-hour bound.','Net residual does not identify writers, and transient peaks can be missed.','Using the larger budget is an independently calculated candidate, not an approved change to the launch guard.']}
out=ROOT/'storage_long_independent_comparison.json';tmp=out.with_suffix('.tmp')
with tmp.open('x') as f:json.dump(result,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
os.replace(tmp,out);print(json.dumps(result),flush=True)
