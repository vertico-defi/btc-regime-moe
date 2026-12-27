"""Metadata-only allocation sampling with a synthetic-artifact breakdown."""
import fcntl,hashlib,json,os,shutil,sys,time,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
from owned_storage_monitor import allocated
from storage_estimator import preview
from storage_monitor import protected_reserve
PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def metadata_snapshot(root):
 root=Path(root).absolute();before=time.monotonic();sizes,untracked=allocated(root);synthetic,untracked_synthetic=allocated(root/'tmp/synthetic');free=shutil.disk_usage(root).free;now=time.monotonic()
 if now-before>10:raise ValueError('storage metadata scan too slow')
 synthetic_total=sum(synthetic.values())
 if synthetic_total>sum(sizes.values()):raise ValueError('synthetic allocation exceeds workspace allocation')
 return {'free_bytes':free,**sizes,'durable_bytes':sizes['database_bytes']+sizes['logs_bytes']+sizes['other_owned_bytes'],'synthetic_artifact_bytes':synthetic_total,'synthetic_database_bytes':synthetic['database_bytes'],'synthetic_log_bytes':synthetic['logs_bytes'],'synthetic_temporary_bytes':synthetic['temporary_bytes'],'untracked_entries':untracked,'untracked_synthetic_entries':untracked_synthetic,'scan_seconds':now-before}
def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 sources={name:sha(HERE/name) for name in ('owned_storage_monitor_v2.py','owned_storage_monitor.py','storage_estimator.py','storage_monitor.py')};os.umask(0o077);fd=os.open(ROOT/'owned_storage_monitor_v2.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'a+') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);name='owned_storage_v2_'+uuid.uuid4().hex;log=ROOT/'logs'/(name+'.jsonl');fd=os.open(log,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600);samples=[];start=time.monotonic()
  with os.fdopen(fd,'w') as stream:
   while True:
    row=metadata_snapshot(ROOT);now=time.monotonic();row['seconds']=now-start;samples.append(row);stream.write(json.dumps(row,sort_keys=True)+'\n');stream.flush();os.fsync(stream.fileno())
    target=samples[0]['seconds']+1800
    if now-start>=target:break
    time.sleep(min(30,target-(now-start)))
  if any(sha(HERE/name)!=digest for name,digest in sources.items()):raise ValueError('metadata sampler source changed')
  projection=json.loads((ROOT/'receipts/SYNTHETIC_33_STORAGE_PROJECTION.json').read_text());logs=json.loads((ROOT/'receipts/SYNTHETIC_LOG_STORAGE_ESTIMATE.json').read_text());stress=json.loads((ROOT/'receipts/PARTIAL_1000_STRESS_REVISED.json').read_text());floor=projection['projected_bytes_per_day_baseline']+logs['uncompressed_bytes_per_day_at_2_seconds'];drain=max(256*1024**2,2*stress['size_bytes_peak_sampled'])
  result={'status':'pass_metadata_measurement_v2_non_authorizing_only','samples':len(samples),'duration_seconds':samples[-1]['seconds'],'first':samples[0],'last':samples[-1],'untracked_entries_max':max(x['untracked_entries'] for x in samples),'untracked_synthetic_entries_max':max(x['untracked_synthetic_entries'] for x in samples),'log_name':log.name,'log_sha256':sha(log),'source_sha256':sources,'preview':preview(samples,protected_reserve(),drain,floor,max(x['temporary_bytes'] for x in samples)),'limitations':['Allocated-block snapshots track the expansion workspace and its synthetic subset; brief changes between scans may be missed.','Net filesystem residual outside watched files is not proof of unrelated-process attribution.','The synthetic 33-policy rate is not an observed live rate; this measurement cannot authorize a pilot or change the launch guard.']};out=ROOT/'receipts/OWNED_STORAGE_MEASUREMENT_V2.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
  with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
  print(json.dumps({k:v for k,v in result.items() if k not in ('first','last','source_sha256','limitations')},sort_keys=True),flush=True)
if __name__=='__main__':main()
