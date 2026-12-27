"""Metadata-only storage measurements for this expansion's own workspaces."""
import json,os,shutil,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];RESERVE=20*1024**3

def safe_folder(folder):
 folder=Path(folder).absolute();allowed=(ROOT/'pilot',ROOT/'runtime',ROOT/'tmp/synthetic')
 if folder.resolve()!=folder or not any(base in folder.parents for base in allowed):raise ValueError('storage samples limited to own pilot, runtime or synthetic fixtures')
 return folder

def protected_reserve():
 data=json.loads((ROOT/'space_budget.json').read_text());budget=data['reserve_bytes']
 if type(budget) is not int or budget<0:raise ValueError('invalid inherited disk reserve')
 return max(RESERVE,6*1024**3+budget)

def sample(folder):
 folder=safe_folder(folder)
 total=0
 for name in ('paper.sqlite3','paper.sqlite3-wal','paper.sqlite3-shm'):
  p=folder/name
  if p.is_symlink():raise ValueError('unsafe pilot file')
  if p.is_file():total+=p.stat().st_size
 return {'wall_ms':time.time_ns()//1000000,'free_bytes':shutil.disk_usage(ROOT).free,'pilot_database_bytes':total}

def append(folder,row):
 folder=safe_folder(folder)
 path=folder/'storage.jsonl';fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_APPEND|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'a') as f:f.write(json.dumps(row,sort_keys=True,allow_nan=False)+'\n');f.flush();os.fsync(f.fileno())

def project(rows,drain_bytes):
 if type(drain_bytes) is not int or drain_bytes<0 or len(rows)<2:raise ValueError('need repeated observations and a nonnegative drain allowance')
 rate=0.
 for a,b in zip(rows,rows[1:]):
  dt=(b['wall_ms']-a['wall_ms'])/1000
  if dt<=0 or any(type(r[k]) is not int or r[k]<0 for r in (a,b) for k in ('wall_ms','free_bytes','pilot_database_bytes')):raise ValueError('invalid or nonmonotone storage observations')
  rate=max(rate,(a['free_bytes']-b['free_bytes'])/dt,(b['pilot_database_bytes']-a['pilot_database_bytes'])/dt)
 free=rows[-1]['free_bytes'];per_day=rate*86400;reserve=protected_reserve();headroom=free-reserve-drain_bytes;duration=(rows[-1]['wall_ms']-rows[0]['wall_ms'])/1000
 enough=duration>=1800 and per_day>0
 return {'measurement_seconds':duration,'measurement_sufficient':enough,'free_bytes':free,'reserve_bytes':reserve,'drain_bytes':drain_bytes,'conservative_bytes_per_day':per_day,'days_to_reserve':None if per_day<=0 else max(0,headroom)/per_day,'margin_24h':enough and headroom>=per_day,'additional_bytes_30_days':None if not enough else max(0,int(reserve+drain_bytes+30*per_day-free+0.999)),'additional_bytes_90_days':None if not enough else max(0,int(reserve+drain_bytes+90*per_day-free+0.999)),'limitations':['Extrapolation uses the largest observed interval growth; it cannot guarantee future storage use.','A zero observed growth rate is not proof of unlimited runway.']}
