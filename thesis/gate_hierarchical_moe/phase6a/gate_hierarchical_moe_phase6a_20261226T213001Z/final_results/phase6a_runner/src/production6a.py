"""Fail-closed replay runner for the 45 registered new Phase 6A accounts."""
import gc,hashlib,json,shutil
from datetime import datetime,timezone
from pathlib import Path
import scope6a
import numpy as np
import design6a,forecast6a,replay6a,runtime6a,store6a
from registry6a import Key,POLICIES
ROOT=Path(__file__).resolve().parents[2];B=scope6a.parent5b(ROOT)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def digest(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def configuration():
 design=design6a.verify(ROOT);path=ROOT/'CONFIG_FROZEN.json'
 if path.is_symlink() or not path.is_file():raise ValueError('verified pilot and frozen execution configuration required')
 c=json.loads(path.read_text())
 if c.get('status')!='frozen_complete' or c.get('design_sha256')!=design or c.get('accounts')!=45 or c.get('reserved_start_ms')!=1767225600000:raise ValueError('invalid execution configuration')
 for n,status in (('pilot/INTEGRATED_VERIFIED.json',scope6a.status('pass_real_pilot_all_five_policies')),('pilot/RECOVERY_VERIFIED.json',scope6a.status('pass_real_fit_forecast_replay_recovery')),('pilot/STORAGE_BUDGET.json',scope6a.status('pass_measured_storage_budget'))):
  p=ROOT/n
  if p.is_symlink() or not p.is_file() or sha(p)!=c.get('prerequisite_sha256',{}).get(n) or json.loads(p.read_text()).get('status')!=status:raise ValueError('invalid production prerequisite '+n)
 budget=json.loads((ROOT/'pilot/STORAGE_BUDGET.json').read_text());available=shutil.disk_usage(ROOT).free
 if budget.get('protected_floor_bytes',0)<20*1024**3 or available<budget['protected_floor_bytes']+budget['remaining_growth_bytes']:raise ValueError('insufficient protected disk headroom')
 return design,sha(path)
def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 design,config=configuration();parent,Upstream=runtime6a.parent(guard);results=[];grid=None
 for fold in (1,2,3):
  if guard() is not True:raise RuntimeError('lost resource guard')
  forecast=forecast6a.generate(fold,guard,ROOT/'fits',ROOT/'forecasts');t=forecast['timestamp'];f=forecast['probabilities'];grid=None;parent.grid_cache=None;gc.collect();grid,identity,month_hashes,exact,simulator=parent.market(fold)
  year=2022+fold;lo=int(datetime(year,1,1,tzinfo=timezone.utc).timestamp()*1000);end=int(datetime(year+1,1,1,tzinfo=timezone.utc).timestamp()*1000)
  if end>1767225600000 or set(month_hashes)!={f'{year}-{m:02}' for m in range(1,13)}:raise ValueError('annual grid boundary')
  for seed in (42,43,44):
   if guard() is not True:raise RuntimeError('lost resource guard')
   upstream=Upstream(fold,seed,seed,'X1','A');pin=parent.pin(upstream,'forecasts');v=parent.evaluation(upstream);b=v.b
   if not np.array_equal(t,v.t):raise ValueError('breakout and directional clock mismatch')
   old=B/'forecasts'/f'fold{fold}_e{seed}';oldbind=json.loads((old/'binding.json').read_text());oldcommit=json.loads((old/'COMMIT.json').read_text())
   if pin!=oldbind['parent_forecast_commit_sha256'] or sha(old/'arrays.npz')!=oldcommit['arrays_sha256'] or sha(old/'binding.json')!=oldcommit['binding_sha256']:raise ValueError('inherited breakout binding')
   with np.load(old/'arrays.npz',allow_pickle=False) as z:
    if not np.array_equal(t,z['timestamp']) or not np.array_equal(b,z['breakout']):raise ValueError('breakout parity')
   for j,policy in enumerate(POLICIES):
    if guard() is not True:raise RuntimeError('lost resource guard')
    key=Key(fold,seed,policy);direction=np.ascontiguousarray(f[:,j]);target=ROOT/'accounts'/key.name;binding={'design_sha256':design,'config_sha256':config,'key':key.name,'forecast_commit_sha256':sha(ROOT/'forecasts'/f'fold{fold}'/'COMMIT.json'),'parent_forecast_commit_sha256':pin,'timestamp_sha256':digest(t),'breakout_sha256':digest(b),'direction_sha256':digest(direction),'grid_month_sha256':month_hashes,'grid_identity':list(identity),'lo':lo,'end':end,'annual_guard_end':end,'screen':'p20','costs':0};out=store6a.verify_arrays(target,'phase6a_annual_account',key.name,binding)
    if out is None:
     out=replay6a.replay(key,t,b,direction,grid,exact,simulator);replay6a.validate(key,t,b,direction,grid,exact,out)
     if set(out)==set(replay6a.FIELDS)|{'terminal'}:out={k:out[k] for k in replay6a.FIELDS}
     if set(out)!=set(replay6a.FIELDS):raise ValueError('account schema')
     store6a.commit_arrays(target,'phase6a_annual_account',key.name,binding,out,compress=True);saved=store6a.verify_arrays(target,'phase6a_annual_account',key.name,binding);replay6a.compare_recovery(out,saved);out=saved
    replay6a.validate(key,t,b,direction,grid,exact,out);results.append({'key':key.name,'commit_sha256':sha(target/'COMMIT.json'),'days':len(out['daily'])});print(json.dumps({'stage':'production_account','key':key.name,'verified':len(results),'total':45}),flush=True)
 if len(results)!=45 or sum(x['days'] for x in results)!=16440:raise ValueError('annual inventory mismatch')
 value={'status':scope6a.status('pass_45_new_annual_accounts'),'design_sha256':design,'config_sha256':config,'accounts':results,'daily_rows':16440};store6a.put_once(ROOT/'receipts/PRODUCTION_ACCOUNTS.json',store6a.encode(value));return value
