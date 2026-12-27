"""Independently recompute the eventual short/long allowance comparison."""
import hashlib,json,math,os,time
from pathlib import Path
R=Path(__file__).resolve().parents[1];target=R/'storage_long_independent_comparison.json'
while not target.is_file():time.sleep(30)
result=json.loads(target.read_text());checked={}
for key,suffix in (('short',''),('long','_long')):
 receipt=R/('storage_baseline'+suffix+'_receipt.json');r=json.loads(receipt.read_text());log=Path(r['log'])
 if log.parent!=R/'logs' or log.is_symlink() or hashlib.sha256(log.read_bytes()).hexdigest()!=result[key]['log_sha256']:raise ValueError('baseline log binding failed')
 rows=[json.loads(line) for line in log.read_text().splitlines()]
 def rate(a,b):
  dt=b['elapsed_seconds']-a['elapsed_seconds'];old=sum(b['legacy_journal_allocated_bytes'].values())-sum(a['legacy_journal_allocated_bytes'].values());own=b['five_workspace_allocated_bytes']-a['five_workspace_allocated_bytes'];return ((a['free_bytes']-b['free_bytes']-old-own)/dt,old/dt)
 overall,old=rate(rows[0],rows[-1]);windows=[]
 for i,a in enumerate(rows):
  eligible=[b for b in rows[i+1:] if b['elapsed_seconds']-a['elapsed_seconds']>=300]
  if eligible:windows.append(max(0.,rate(a,eligible[0])[0]))
 windows.sort();q90=windows[math.ceil(.9*len(windows))-1];other=max(1024**3,math.ceil(2*max(0.,overall,q90)*86400));legacy=max(256*1024**2,math.ceil(2*max(0.,old)*86400));expected=result[key]['estimate']
 if (other,legacy,len(windows))!=(expected['unexplained_24h_allowance_bytes'],expected['legacy_24h_allowance_bytes'],expected['rolling_window_count']) or any(abs(x-y)>1e-8 for x,y in ((overall,expected['unexplained_mean_bytes_per_second']),(old,expected['legacy_mean_bytes_per_second']),(q90,expected['unexplained_rolling_p90_bytes_per_second']))):raise ValueError('independent allowance mismatch '+key)
 checked[key]={'unexplained_24h_bytes':other,'legacy_24h_bytes':legacy,'windows':len(windows),'mean_bytes_per_second':overall,'p90_bytes_per_second':q90}
out={'status':'pass_independent_capacity_arithmetic_only','checked':checked,'comparison_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'limitations':['Neither metadata baseline proves a future 24-hour upper bound.','No guard settings or launch decisions were changed.']};dest=R/'storage_long_arithmetic_recheck.json';fd=os.open(dest,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'w') as f:json.dump(out,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps(out),flush=True)
