"""Bounded, authenticated stream loading and serial Phase 3A account execution."""
import datetime, hashlib, json, os, resource, sys, time
from pathlib import Path
import numpy as np
import engine
from paths import run_account
from routing import ARMS
P=Path(__file__).resolve().parent.parent; ROOT=P.parents[1]
A=ROOT/'experiments/gate_hierarchical_moe'; B=ROOT/'experiments/gate_hierarchical_moe_phase2_20261221T095433Z'; F=ROOT/'experiments/gate_hierarchical_moe_phase1f_20261220T173246Z'
BASE=1625097600000; STOP=1767225600000; DAY=86400000
_GRID_VERIFIED={}

def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def atomic(p,x):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n');os.replace(tmp,p)
def status(phase,**kw):
 d={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'phase':phase,'pid':os.getpid(),**kw};atomic(P/'status.json',d)
 with (P/'events.jsonl').open('a') as f:f.write(json.dumps(d,allow_nan=False)+'\n')
 print(json.dumps(d,allow_nan=False),flush=True)
def resolver():
 p=A/'decimal_midpoint.py';prov=F/'review/provenance.json';cf=F/'CONFIG_FROZEN.json';assert sha(prov)==json.loads(cf.read_text())['provenance_sha'];source=json.loads(prov.read_text())['sources'];assert sha(p)==source[p.relative_to(ROOT).as_posix()];sys.path.insert(1,str(A));import decimal_midpoint
 assert Path(decimal_midpoint.__file__).resolve()==p.resolve();r=decimal_midpoint.DecimalMidpoint()
 def exact(x,y):
  if not (BASE<=x<y<STOP):raise ValueError('decimal lookup outside permitted period')
  return r.direction(x,y)
 return exact
def year_grid(lo,hi):
 if not (BASE<=lo<hi<=STOP and (lo-BASE)%100==0 and (hi-lo)%100==0):raise ValueError('grid exceeds permitted interval')
 source=ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat'
 manifest=A/'RUN_MANIFEST.json';hashes=A/'data/midpoint_hashes.json'
 if sha(manifest)!='f332fe6bb95e30f32314eaf6e15e6790a3883d88ef8574e8710ac0c361b062bf' or sha(hashes)!=json.loads(manifest.read_text())['files']['data/midpoint_hashes.json']:raise ValueError('grid manifest identity mismatch')
 prepath=P/'review/preflight.json';design=P/'DESIGN_FROZEN.json'
 if design.exists() and sha(prepath)!=json.loads(design.read_text())['preflight_sha256']:raise ValueError('grid preflight digest changed after design freeze')
 pre=json.loads(prepath.read_text());expected={r['month']:r for r in pre['grid_months']}
 if pre.get('status')!='pass' or len(expected)!=49:raise ValueError('grid preflight missing or incomplete')
 first=datetime.datetime.fromtimestamp(lo/1000,datetime.timezone.utc).strftime('%Y-%m');last=datetime.datetime.fromtimestamp((hi-1)/1000,datetime.timezone.utc).strftime('%Y-%m')
 st=source.stat();identity=(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns);months=json.loads(hashes.read_text())['months'];offset=0;selected=[]
 with source.open('rb',buffering=0) as f:
  for month,item in months.items():
   if month>'2025-12':break
   size=item['bytes']
   if first<=month<=last:
    row=expected.get(month)
    if row is None or row['bytes']!=size or row['sha256']!=item['sha256']:raise ValueError('grid preflight identity mismatch: '+month)
    if _GRID_VERIFIED.get(month)!=identity:
     f.seek(offset);h=hashlib.sha256();left=size
     while left:
      chunk=f.read(min(4*1024*1024,left))
      if not chunk:raise ValueError('truncated grid: '+month)
      h.update(chunk);left-=len(chunk)
     if h.hexdigest()!=item['sha256']:raise ValueError('grid digest mismatch: '+month)
     _GRID_VERIFIED[month]=identity
     print('GRID_REVALIDATED',month,flush=True)
    selected.append(month)
   offset+=size
  after=os.fstat(f.fileno())
  if (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)!=identity:raise ValueError('grid changed during verification')
 if not selected or selected[0]!=first or selected[-1]!=last:raise ValueError('grid months do not cover requested bounds')
 return np.memmap(source,mode='r',dtype='float64',offset=(lo-BASE)//100*8,shape=((hi-lo)//100,))
def load_stream(fold,seed,arm,*,hi=None):
 if fold not in (1,2,3) or seed not in (42,43,44) or arm not in ARMS:raise ValueError('invalid key')
 import pandas as pd
 split=A/'split_manifest.json';head=B/'HEAD_FIT_CONFIG.json';cfg=B/'CONFIG_FROZEN.json'
 assert sha(cfg)=='dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5' and sha(head)==json.loads(cfg.read_text())['artifact_sha256']['HEAD_FIT_CONFIG.json']
 spec=json.loads(head.read_text());assert sha(split)==spec['dependencies']['split_sha256'];lo,end=[int(pd.Timestamp(x).timestamp()*1000) for x in json.loads(split.read_text())['folds'][fold-1]['E']]
 until=end if hi is None else int(hi)
 if not lo<until<=end<=STOP:raise ValueError('invalid replay boundary')
 transform=A/f'runs/phase1/fold{fold}_seed{seed}/transforms.json';assert sha(transform)==spec['dependencies']['transform_hashes'][f'fold{fold}_seed{seed}'];cutoff=float(json.loads(transform.read_text())['training_hit_prevalence'])
 pre=json.loads((P/'review/preflight.json').read_text());matches=[v for v in pre['streams'] if (v['fold'],v['seed'])==(fold,seed)];assert pre['status']=='pass' and len(matches)==1 and cutoff==matches[0]['cutoff'] and 0<cutoff<1
 stream=P/f'data/fold{fold}_seed{seed}_E.npz';marker=json.loads((P/f'data/fold{fold}_seed{seed}_E_COMMIT.json').read_text());assert marker['U_exact_reuse'] and marker['breakout_exact_reuse'] and sha(stream)==marker['sha256']
 with np.load(stream,allow_pickle=False) as z:
  t=z['timestamp'];n=int(np.searchsorted(t,until));t=t[:n].copy();b=z['B'][:n].copy();p=z[f'p_{arm}'][:n].copy();groups=z['group'][:n].copy()
 if not len(t) or t.dtype!=np.int64 or t[0]<lo or t[-1]>=until or not np.all(np.diff(t)>0) or not np.isin(groups,range(5)).all():raise ValueError('invalid stream')
 if not np.isfinite(b).all() or not np.isfinite(p).all() or ((b<0)|(b>1)|(p<0)|(p>1)).any():raise ValueError('invalid forecast')
 return dict(timestamp=t,B=b,direction=p,group=groups,cutoff=cutoff,lo=lo,hi=until,guard_end=end,stream_sha256=marker['sha256'])
def identity(cfg_hash,key,stream,pilot):
 d={'config_sha256':cfg_hash,'key':list(key),'stream_sha256':stream['stream_sha256'],'pilot':bool(pilot),'lo':stream['lo'],'hi':stream['hi'],'guard_end':stream['guard_end'],'cutoff':stream['cutoff']};return hashlib.sha256(json.dumps(d,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def run_one(dest,key,cfg_hash,stream,grid,exact,*,pilot,interrupt=False):
 return run_account(dest,key,identity(cfg_hash,key,stream,pilot),pilot=pilot,lo=stream['lo'],hi=stream['hi'],guard_end=stream['guard_end'],t=stream['timestamp'],b=stream['B'],p=stream['direction'],groups=stream['group'],grid=grid,cutoff=stream['cutoff'],decimal_direction=exact,interrupt_after_trace=interrupt)
def same(a,b):
 r,t=a[:2];q,u=b[:2]
 for k in ('trades','events','daily_returns','turnover','equity','minimum_equity','maximum_equity','group_stats','cash_recovered_days'):assert engine.clean(r[k])==engine.clean(q[k]),k
 assert set(t)==set(u)
 for k in t:assert np.array_equal(t[k],u[k]),k

def pilot(design_hash):
 import phase3a_pilot_checks
 recovery=phase3a_pilot_checks.check()
 out=P/'review/pilot_check.json';exact=resolver();start=time.monotonic();sample=load_stream(1,42,'U');lo=sample['lo'];guard=sample['guard_end'];day=7
 while lo+day*DAY<guard:
  hi=lo+day*DAY;grid=year_grid(lo,hi);records={};state={};status('pilot',days=day,completed=0,expected=10)
  for arm in ARMS:
   stream=load_stream(1,42,arm,hi=hi)
   try:r=run_one(P/f'pilot/day{day}/{arm}',(1,42,arm),design_hash,stream,grid,exact,pilot=True)
   except RuntimeError as e:
    if 'unresolved' not in str(e):raise
    break
   records[arm]=r;state[arm]={'fills':len(r[0]['trades']),'accounting':r[2]['status']};status('pilot',days=day,arm=arm,completed=len(records),expected=10)
  if len(records)==len(ARMS):break
  day+=1
 else:raise RuntimeError('no common flat pilot boundary')
 chosen=next((x for x in ARMS if len(records[x][0]['trades'])>0),None)
 if chosen is None:raise RuntimeError('pilot has no fills; independent filled replay reference required')
 stream=load_stream(1,42,chosen,hi=hi);dest=P/f'pilot/restart_day{day}/{chosen}'
 if not (dest/'COMMIT.json').exists():
  try:run_one(dest,(1,42,chosen),design_hash,stream,grid,exact,pilot=True,interrupt=True)
  except InterruptedError:pass
  else:raise AssertionError('deliberate interruption not observed')
 resumed=run_one(dest,(1,42,chosen),design_hash,stream,grid,exact,pilot=True);same(records[chosen],resumed)
 u_check=phase3a_pilot_checks.check_u(records['U'],hi)
 left,right=records['N'][1],records['A'][1];assert np.array_equal(left['timestamp'],right['timestamp']);divergence={}
 for label,key in (('forecast','direction'),('order','order'),('position','position')):
  where=np.flatnonzero(left[key]!=right[key]);divergence[label]=int(left['timestamp'][where[0]]) if len(where) else None
 action=np.flatnonzero((left['order']!=right['order'])|(left['position']!=right['position']))
 example=None
 if len(action):
  i=int(action[0]);example={'timestamp':int(left['timestamp'][i]),'cutoff':float(stream['cutoff']),'direction_thresholds':[0.45,0.55],'N':{},'A':{}}
  for name,tr in (('N',left),('A',right)):
   for field in ('B','direction','scheduled','flat_opportunity','position','pending','order'):
    example[name][field]=tr[field][i].item()
  for name in ('N','A'):
   v=example[name];v['breakout_pass']=v['B']>=example['cutoff'];v['direction_signal']='long' if v['direction']>=.55 else ('short' if v['direction']<=.45 else 'abstain')
  n,a=example['N'],example['A']
  if n['direction_signal']!=a['direction_signal']:reason='The raw direction signals differ at this origin.'
  elif any(n[k]!=a[k] for k in ('flat_opportunity','position','pending','scheduled')):reason='The accounts differ in schedule, availability, pending state or position at this origin.'
  else:raise ValueError('first pilot action divergence is not explained by signal or account state')
  example['explanation']=reason+' Breakout, schedule, opportunity and order values are recorded for both accounts.'
 atomic(P/'review/pilot_divergence.json',{'first_gate_divergence_utc_ms':divergence,'first_action_detail':example,'no_action_divergence':not len(action),'selection':'first chronological divergence'})
 d={'status':'pass','design_sha256':design_hash,'fold':1,'seed':42,'start_ms':lo,'end_ms':hi,'guard_end_ms':guard,'days':day,'arms':state,'replay_restart_arm':chosen,'fit_recovery':recovery,'U_reference':u_check,'first_divergence':'pilot_divergence.json','elapsed_seconds':time.monotonic()-start};atomic(out,d);status('pilot_complete',days=day,arms=len(records));return d

def verify_key_sets():
 keys=[(f,s) for f in (1,2,3) for s in (42,43,44)]
 def exact_paths(pattern,expected,label):
  actual={p.relative_to(P).as_posix() for p in P.glob(pattern) if p.is_file()}
  if actual!=expected:raise ValueError(label+' key set mismatch; missing='+str(sorted(expected-actual))+' unexpected='+str(sorted(actual-expected)))
 exact_paths('data/fold*_seed*_bank_COMMIT.json',{f'data/fold{f}_seed{s}_bank_COMMIT.json' for f,s in keys},'banks')
 exact_paths('models/fold*_seed*/*/COMMIT.json',{f'models/fold{f}_seed{s}/{a}/COMMIT.json' for f,s in keys for a in ('E1','E2','E3','E4','S')},'expert and single fits')
 exact_paths('allocators/fold*_seed*/*/COMMIT.json',{f'allocators/fold{f}_seed{s}/{a}/COMMIT.json' for f,s in keys for a in ('A','N')},'allocator fits')
 exact_paths('allocators/fold*_seed*/K.json',{f'allocators/fold{f}_seed{s}/K.json' for f,s in keys},'constant solutions')
 exact_paths('calibration/fold*_seed*_*.json',{f'calibration/fold{f}_seed{s}_{a}.json' for f,s in keys for a in ARMS},'calibrations')
 exact_paths('runs/fold*_seed*/*/COMMIT.json',{f'runs/fold{f}_seed{s}/{a}/COMMIT.json' for f,s in keys for a in ARMS},'annual accounts')

def production(config_hash):
 pilot=json.loads((P/'review/pilot_check.json').read_text());assert pilot['status']=='pass';expected={(f,s,a) for f in (1,2,3) for s in (42,43,44) for a in ARMS};assert len(expected)==90
 exact=resolver();completed=0;durations=[];started=time.monotonic()
 for fold in (1,2,3):
  sample=load_stream(fold,42,'U');grid=year_grid(sample['lo'],sample['guard_end'])
  for seed in (42,43,44):
   for arm in ARMS:
    key=(fold,seed,arm);stream=load_stream(*key);tic=time.monotonic();status('production',completed=completed,expected=90,key=list(key),stage='start');r,tr,receipt,cached=run_one(P/f'runs/fold{fold}_seed{seed}/{arm}',key,config_hash,stream,grid,exact,pilot=False);elapsed=time.monotonic()-tic
    if not cached:durations.append(elapsed)
    completed+=1;status('production',completed=completed,expected=90,key=list(key),stage='verified',elapsed_seconds=round(time.monotonic()-started,2),path_seconds=round(elapsed,2),eta_seconds=(sum(durations)/len(durations)*(90-completed) if durations else None),max_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,reused=cached);del r,tr
  del grid
 assert completed==90
 verify_key_sets()
 atomic(P/'review/production_complete.json',{'status':'pass','config_sha256':config_hash,'banks':9,'adam_fits':63,'constant_solutions':9,'calibrations':90,'accounts':90,'exact_key_sets':'pass','elapsed_session_seconds':time.monotonic()-started});status('production_complete',completed=90,expected=90)
