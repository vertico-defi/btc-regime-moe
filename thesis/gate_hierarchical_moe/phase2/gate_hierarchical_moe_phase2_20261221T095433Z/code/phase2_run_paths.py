"""Frozen Phase 2 pilot and production account execution, without scoring labels.

This component requires a complete CONFIG_FROZEN.json and is not a supervisor.
"""
import datetime,hashlib,json,os,resource,sys,time
from pathlib import Path
import numpy as np
import engine
from phase2_stream_loader import load_stream
from phase2_paths import run_account
from decision_stream import ARMS
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';F=ROOT/'experiments/gate_hierarchical_moe_phase1f_20261220T173246Z';BASE=1625097600000;STOP=1767225600000;DAY=86400000

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def atomic(p,x):
 p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n');os.replace(tmp,p)
def status(phase,**kw):
 d={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'phase':phase,**kw};atomic(P/'status.json',d)
 with (P/'events.jsonl').open('a') as f:f.write(json.dumps(d)+'\n')
 print(json.dumps(d),flush=True)
def config():
 p=P/'CONFIG_FROZEN.json'
 if not p.is_file():raise RuntimeError('complete Phase 2 protocol configuration is not frozen')
 d=json.loads(p.read_text());
 if d.get('status')!='frozen_complete':raise ValueError('incomplete Phase 2 configuration')
 for name,digest in d['code_sha256'].items():
  if sha(P/'code'/name)!=digest:raise ValueError('frozen code changed: '+name)
 if sha(P/'run_phase2_remaining.sh')!=d['launcher_sha256']:raise ValueError('frozen launcher changed')
 for name,digest in d['artifact_sha256'].items():
  rel=Path(name)
  if rel.is_absolute() or '..' in rel.parts or sha(P/rel)!=digest:raise ValueError('frozen artifact changed: '+name)
 return d,sha(p)
def resolver():
 p=A/'decimal_midpoint.py';prov=F/'review/provenance.json';cf=F/'CONFIG_FROZEN.json';assert sha(prov)==json.loads(cf.read_text())['provenance_sha'];source=json.loads(prov.read_text())['sources'];assert sha(p)==source[p.relative_to(ROOT).as_posix()];sys.path.insert(1,str(A));import decimal_midpoint
 assert Path(decimal_midpoint.__file__).resolve()==p.resolve();r=decimal_midpoint.DecimalMidpoint()
 def exact(x,y):
  if not (BASE<=x<y<STOP):raise ValueError('decimal lookup outside permitted period')
  return r.direction(x,y)
 return exact
def year_grid(lo,hi):
 if not (BASE<=lo<hi<=STOP and (lo-BASE)%100==0 and (hi-lo)%100==0):raise ValueError('grid exceeds permitted interval')
 return np.memmap(ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64',offset=(lo-BASE)//100*8,shape=((hi-lo)//100,))
def identity(cfg_hash,key,stream,pilot):
 fields={'config_sha256':cfg_hash,'key':list(key),'stream_sha256':stream['stream_sha256'],'pilot':bool(pilot),'lo':stream['lo'],'hi':stream['hi'],'guard_end':stream['guard_end'],'cutoff':stream['cutoff']};return hashlib.sha256(json.dumps(fields,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def run_one(dest,key,cfg_hash,stream,grid,exact,*,pilot,interrupt=False):
 fp=identity(cfg_hash,key,stream,pilot);return run_account(dest,key,fp,pilot=pilot,lo=stream['lo'],hi=stream['hi'],guard_end=stream['guard_end'],t=stream['timestamp'],b=stream['B'],p=stream['direction'],groups=stream['group'],grid=grid,cutoff=stream['cutoff'],decimal_direction=exact,interrupt_after_trace=interrupt)
def same(a,b):
 r,t=a[:2];q,u=b[:2]
 for k in ('trades','events','daily_returns','turnover','equity','minimum_equity','maximum_equity','group_stats','cash_recovered_days'):assert engine.clean(r[k])==engine.clean(q[k]),k
 assert set(t)==set(u)
 for k in t:assert np.array_equal(t[k],u[k]),k

def pilot():
 _,cfg_hash=config();gate_fixture=json.loads((P/'review/real_gate_recovery.json').read_text());assert gate_fixture['status']=='pass' and gate_fixture['production_fits_modified'] is False
 out=P/'review/pilot_check.json'
 if out.exists():
  d=json.loads(out.read_text());assert d['status']=='pass' and d['config_sha256']==cfg_hash;exact=resolver();lo=d['start_ms'];hi=d['end_ms'];guard=d['guard_end_ms'];grid=year_grid(lo,hi);records={}
  for arm in ARMS:
   stream=load_stream(1,42,arm,hi=hi);dest=P/f'pilot/day{d["days"]}/{arm}'
   if not (dest/'COMMIT.json').is_file():raise ValueError('verified pilot marker missing: '+arm)
   result=run_one(dest,(1,42,arm),cfg_hash,stream,grid,exact,pilot=True);assert result[3] is True;records[arm]=result
  for x,y in (('A','A0'),('N','N0')):same(records[x],records[y])
  return d
 exact=resolver();full=load_stream(1,42,'T');lo=full['lo'];guard=full['guard_end'];day=7;last_error=None
 while lo+day*DAY<guard:
  hi=lo+day*DAY;grid=year_grid(lo,hi);records={};state={};status('pilot',days=day,arm=None,completed=0,expected=9)
  for arm in ARMS:
   stream=load_stream(1,42,arm,hi=hi);key=(1,42,arm)
   try:result=run_one(P/f'pilot/day{day}/{arm}',key,cfg_hash,stream,grid,exact,pilot=True)
   except RuntimeError as e:
    if 'unresolved_position_or_order' not in str(e):raise
    last_error=str(e);break
   records[arm]=result;state[arm]={'fills':len(result[0]['trades']),'accounting':result[2]['status']};status('pilot',days=day,arm=arm,completed=len(records),expected=9)
  if len(records)==9:break
  day+=1
 else:raise RuntimeError('no common flat pilot boundary: '+str(last_error))
 for x,y in (('A','A0'),('N','N0')):same(records[x],records[y])
 # Exercise a separate uncommitted replay, then resume and compare all economic fields.
 chosen=next((x for x in ARMS if len(records[x][0]['trades'])>0),None)
 if chosen is None:
  ref=json.loads((P/'review/adapter_reference.json').read_text());assert ref['status']=='pass' and ref['trade_count']>0
 else:
  stream=load_stream(1,42,chosen,hi=hi);key=(1,42,chosen);dest=P/f'pilot/restart_day{day}/{chosen}'
  if not (dest/'COMMIT.json').exists():
   try:run_one(dest,key,cfg_hash,stream,grid,exact,pilot=True,interrupt=True)
   except InterruptedError:pass
   else:raise AssertionError('deliberate interruption not observed')
  resumed=run_one(dest,key,cfg_hash,stream,grid,exact,pilot=True);same(records[chosen],resumed)
 # Retain fixed first-fill examples and the earliest gate divergence locally for review.
 examples={}
 for arm in ARMS:
  examples[arm]=[{k:v[k] for k in ('entry_slot','exit_slot','side','entry_price','exit_price','reason','return')} for v in records[arm][0]['trades'][:3]]
 left=records['N'][1];right=records['A'][1];assert np.array_equal(left['timestamp'],right['timestamp']);div={}
 for label,key in (('forecast','direction'),('order','order'),('position','position')):
  where=np.flatnonzero(left[key]!=right[key]);div[label]=int(left['timestamp'][where[0]]) if len(where) else None
 atomic(P/'review/pilot_examples.json',{'first_fills':examples,'first_gate_divergence_utc_ms':div,'selection':'first chronological examples; no return-based selection'})
 d={'status':'pass','config_sha256':cfg_hash,'fold':1,'seed':42,'start_ms':lo,'end_ms':hi,'guard_end_ms':guard,'days':day,'arms':state,'replay_restart_arm':chosen,'gate_recovery_fixture':'pass','neutral_identities':'pass','all_flat_reference_fallback':chosen is None,'reference':'independent per-trade verify_account on every pilot fill; first examples in pilot_examples.json'};atomic(out,d);status('pilot_complete',days=day,arms=9);return d

def production():
 cfg,cfg_hash=config();p=json.loads((P/'review/pilot_check.json').read_text());assert p['status']=='pass' and p['config_sha256']==cfg_hash;expected={(f,s,a) for f in (1,2,3) for s in (42,43,44) for a in ARMS};assert len(expected)==81 and {tuple(x) for x in cfg['expected_keys']}==expected;exact=resolver();completed=0;durations=[];started=time.monotonic()
 for fold in (1,2,3):
  sample=load_stream(fold,42,'T');lo=sample['lo'];hi=sample['guard_end'];grid=year_grid(lo,hi)
  for seed in (42,43,44):
   for arm in ARMS:
    key=(fold,seed,arm);stream=load_stream(*key);dest=P/f'runs/fold{fold}_seed{seed}/{arm}';tic=time.monotonic();status('production',completed=completed,expected=81,key=list(key),stage='start');r,tr,receipt,cached=run_one(dest,key,cfg_hash,stream,grid,exact,pilot=False);elapsed=time.monotonic()-tic
    if not cached:durations.append(elapsed)
    completed+=1;status('production',completed=completed,expected=81,key=list(key),stage='verified',elapsed_seconds=round(time.monotonic()-started,2),path_seconds=round(elapsed,2),eta_seconds=(sum(durations)/len(durations)*(81-completed) if durations else None),max_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,reused=cached)
    del r,tr
  del grid
 assert completed==81;atomic(P/'review/production_complete.json',{'status':'pass','config_sha256':cfg_hash,'accounts':81,'elapsed_session_seconds':time.monotonic()-started});status('production_complete',completed=81,expected=81)
