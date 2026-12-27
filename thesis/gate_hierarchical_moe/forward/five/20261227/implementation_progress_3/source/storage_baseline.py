"""Bounded metadata-only baseline; never authorizes or launches a pilot."""
import hashlib,json,os,shutil,time,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];LEGACY=ROOT.parent/'gate_moe_forward/paper_state'; DURATION=1800;INTERVAL=30;reserve=20*1024**3
def allocation(path):
 total=0
 for base,dirs,files in os.walk(path,followlinks=False):
  dirs[:]=[d for d in dirs if not (Path(base)/d).is_symlink()]
  for name in files:
   try:
    p=Path(base)/name
    if not p.is_symlink():total+=p.stat().st_blocks*512
   except FileNotFoundError:pass
 return total
def legacy_bytes():
 out={}
 for name in ('paper.sqlite3','paper.sqlite3-wal','paper.sqlite3-shm'):
  p=LEGACY/name
  try:out[name]=p.stat().st_blocks*512
  except FileNotFoundError:out[name]=0
 return out
log=ROOT/'logs'/('storage_baseline_'+uuid.uuid4().hex+'.jsonl');beg=time.monotonic();records=[]
with log.open('x') as stream:
 while True:
  now=time.monotonic(); free=shutil.disk_usage(ROOT).free
  row={'wall_utc_ms':time.time_ns()//1000000,'elapsed_seconds':now-beg,'free_bytes':free,'five_workspace_allocated_bytes':allocation(ROOT),'legacy_journal_allocated_bytes':legacy_bytes()};stream.write(json.dumps(row,sort_keys=True)+'\n');stream.flush();os.fsync(stream.fileno());records.append(row)
  if free<reserve+64*1024**2:raise RuntimeError('protected reserve margin reached')
  if now-beg>=DURATION:break
  time.sleep(min(INTERVAL,DURATION-(now-beg)))
if len(records)<50 or records[-1]['elapsed_seconds']<DURATION:raise ValueError('baseline insufficient duration or samples')
a,b=records[0],records[-1];delta=b['five_workspace_allocated_bytes']-a['five_workspace_allocated_bytes'];legacy=sum(b['legacy_journal_allocated_bytes'].values())-sum(a['legacy_journal_allocated_bytes'].values());free_loss=a['free_bytes']-b['free_bytes'];residual=free_loss-delta-legacy
result={'status':'pass_metadata_baseline_not_pilot_authorization','duration_seconds':b['elapsed_seconds'],'samples':len(records),'free_first':a['free_bytes'],'free_last':b['free_bytes'],'workspace_net_bytes':delta,'legacy_journal_net_bytes':legacy,'unexplained_net_bytes':residual,'log':str(log),'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'limitations':['Net residual does not identify unrelated writers or measure gross write traffic.','Sampling can miss transient WAL or allocation peaks.','Thirty minutes does not establish a safe 24-hour forecast.','Five-policy live growth and launch margin remain unmeasured.']}
with (ROOT/'storage_baseline_receipt.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps(result),flush=True)
