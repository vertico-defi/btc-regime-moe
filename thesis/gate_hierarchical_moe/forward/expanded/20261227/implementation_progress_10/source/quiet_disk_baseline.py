"""Low-rate filesystem-only measurement; never accesses exchange data."""
import fcntl,json,os,shutil,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));from storage_monitor import protected_reserve
PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python'
def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 os.umask(0o077);lock=(ROOT/'quiet_disk_baseline.lock').open('a+')
 try:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);out=ROOT/'logs/quiet_disk_baseline.jsonl';start=time.monotonic();observations=[]
  while True:
   now=time.monotonic();row={'utc_ms':time.time_ns()//1000000,'elapsed_seconds':round(now-start,3),'free_bytes':shutil.disk_usage(ROOT).free,'reserve_bytes':protected_reserve()};observations.append(row)
   fd=os.open(out,os.O_CREAT|os.O_APPEND|os.O_WRONLY|os.O_NOFOLLOW,0o600)
   with os.fdopen(fd,'a') as f:f.write(json.dumps(row,sort_keys=True)+'\n');f.flush();os.fsync(f.fileno())
   if now-start>=1800:break
   time.sleep(min(30,1800-(now-start)))
  rates=[]
  for i,a in enumerate(observations):
   for b in observations[i+1:]:
    dt=b['elapsed_seconds']-a['elapsed_seconds']
    if 300<=dt<=360:rates.append(max(0,(a['free_bytes']-b['free_bytes'])/dt*86400))
  if not rates:raise ValueError('insufficient five-minute storage windows')
  daily=max(rates);last=observations[-1];result={'status':'quiet_post_tests_disk_baseline_only','duration_seconds':last['elapsed_seconds'],'samples':len(observations),'free_bytes':last['free_bytes'],'reserve_bytes':last['reserve_bytes'],'max_5min_extrapolated_bytes_per_day':daily,'headroom_bytes':last['free_bytes']-last['reserve_bytes'],'limitations':['Filesystem-wide metadata only; the maximum observed five-minute rate is an extrapolation, not a guarantee.','This is not a measurement of prospective live pilot growth and cannot alone approve a launch.']};p=ROOT/'receipts/QUIET_DISK_BASELINE.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
  with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
  print(json.dumps({k:v for k,v in result.items() if k!='limitations'}),flush=True)
 finally:lock.close()
if __name__=='__main__':main()
