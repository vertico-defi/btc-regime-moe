"""Prepare, but do not install, a componentwise conservative capacity update."""
import hashlib,json,os,sys,time
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'src'))
from capacity_policy_candidate import calculate
comparison=R/'storage_long_independent_comparison.json';recheck=R/'storage_long_arithmetic_recheck.json'
while not (comparison.is_file() and recheck.is_file()):time.sleep(30)
a=json.loads(comparison.read_text());b=json.loads(recheck.read_text())
if a.get('status')!='audited_measurements_not_launch_authorization' or b.get('status')!='pass_independent_capacity_arithmetic_only' or b.get('comparison_sha256')!=hashlib.sha256(comparison.read_bytes()).hexdigest():raise ValueError('baseline audit not authenticated')
config=json.loads((R/'space_budget.json').read_text());stress=json.loads((R/'five_stress_receipt.json').read_text());peak=stress.get('peak_sampled_file_sizes_bytes',{}).get('paper.sqlite3-wal',0)
candidate=calculate(config['reserve_bytes'],a['short']['estimate'],a['long']['estimate'],peak)
out={'status':'candidate_only_not_installed_not_launch_authorization','budget':candidate,'comparison_sha256':hashlib.sha256(comparison.read_bytes()).hexdigest(),'independent_recheck_sha256':hashlib.sha256(recheck.read_bytes()).hexdigest(),'policy_sha256':hashlib.sha256((R/'src/capacity_policy_candidate.py').read_bytes()).hexdigest(),'limitations':['Neither observed baseline guarantees future peak activity.','Preserves the stricter per-component allowance and configured reserve.','Existing pilot supervisor and resource guard are not modified.']};dest=R/'capacity_policy_candidate_receipt.json';fd=os.open(dest,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'w') as f:json.dump(out,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps(out),flush=True)
