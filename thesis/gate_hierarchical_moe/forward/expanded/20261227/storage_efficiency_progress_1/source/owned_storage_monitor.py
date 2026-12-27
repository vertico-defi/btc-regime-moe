"""Metadata-only sampling of expansion-owned allocations; never accesses legacy data."""
import fcntl,json,os,shutil,stat,sys,time,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));from storage_estimator import preview;from storage_monitor import protected_reserve
PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python'

def allocated(root):
 root=Path(root).absolute()
 if root.resolve()!=root:raise ValueError('unsafe monitored root')
 rootstat=root.stat();dev=rootstat.st_dev;seen={(dev,rootstat.st_ino)};sizes={'database_bytes':0,'logs_bytes':0,'other_owned_bytes':rootstat.st_blocks*512,'temporary_bytes':0};untracked=0
 for folder,dirs,files in os.walk(root,followlinks=False):
  kept=[]
  for name in dirs:
   p=Path(folder)/name
   try:s=p.lstat()
   except FileNotFoundError:untracked+=1;continue
   if stat.S_ISLNK(s.st_mode) or s.st_dev!=dev:untracked+=1
   elif stat.S_ISDIR(s.st_mode):
    kept.append(name);identity=(s.st_dev,s.st_ino)
    if identity not in seen:seen.add(identity);sizes['other_owned_bytes']+=s.st_blocks*512
  dirs[:]=kept
  for name in files:
   p=Path(folder)/name
   try:s=p.lstat()
   except FileNotFoundError:untracked+=1;continue
   if stat.S_ISLNK(s.st_mode) or not stat.S_ISREG(s.st_mode) or s.st_dev!=dev:untracked+=1;continue
   identity=(s.st_dev,s.st_ino)
   if identity in seen:continue
   seen.add(identity)
   if name.endswith(('-wal','-shm','.tmp')) or name.startswith('.pending_'):kind='temporary_bytes'
   elif name.endswith(('.sqlite3','.db')):kind='database_bytes'
   elif name.endswith(('.log','.jsonl','.gml')):kind='logs_bytes'
   else:kind='other_owned_bytes'
   sizes[kind]+=s.st_blocks*512
 return sizes,untracked

def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 os.umask(0o077);lockfd=os.open(ROOT/'owned_storage_monitor.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 with os.fdopen(lockfd,'a+') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);name='owned_storage_'+uuid.uuid4().hex;log=ROOT/'logs'/(name+'.jsonl');fd=os.open(log,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600);samples=[];start=time.monotonic()
  with os.fdopen(fd,'w') as stream:
   while True:
    before=time.monotonic();sizes,untracked=allocated(ROOT);free=shutil.disk_usage(ROOT).free;now=time.monotonic()
    if now-before>10:raise ValueError('storage metadata scan too slow')
    row={'seconds':now-start,'free_bytes':free,**sizes,'durable_bytes':sizes['database_bytes']+sizes['logs_bytes']+sizes['other_owned_bytes'],'untracked_entries':untracked,'scan_seconds':now-before};samples.append(row);stream.write(json.dumps(row,sort_keys=True)+'\n');stream.flush();os.fsync(stream.fileno())
    if now-start>=1800:break
    time.sleep(min(30,1800-(now-start)))
  projection=json.loads((ROOT/'receipts/SYNTHETIC_33_STORAGE_PROJECTION.json').read_text());logs=json.loads((ROOT/'receipts/SYNTHETIC_LOG_STORAGE_ESTIMATE.json').read_text());stress=json.loads((ROOT/'receipts/PARTIAL_1000_STRESS_REVISED.json').read_text());floor=projection['projected_bytes_per_day_baseline']+logs['uncompressed_bytes_per_day_at_2_seconds'];drain=max(256*1024**2,2*stress['size_bytes_peak_sampled'])
  result={'status':'pass_metadata_measurement_non_authorizing_only','samples':len(samples),'duration_seconds':samples[-1]['seconds'],'first':samples[0],'last':samples[-1],'untracked_entries_max':max(x['untracked_entries'] for x in samples),'preview':preview(samples,protected_reserve(),drain,floor,max(x['temporary_bytes'] for x in samples)),'limitations':['Tracks allocated blocks under the expansion workspace only; symlinks, separate mounts, instantaneous spikes and unrelated processes that write and delete between samples are not fully observable.','Filesystem residual is net outside watched files, not proof of unrelated-process attribution.','The synthetic 33-policy rate is not an observed live rate; this measurement cannot authorize a pilot or change the launch guard.']};out=ROOT/'receipts/OWNED_STORAGE_MEASUREMENT.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
  with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
  print(json.dumps({k:v for k,v in result.items() if k not in ('first','last','limitations')},sort_keys=True),flush=True)
if __name__=='__main__':main()
