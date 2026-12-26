"""Restartable, strictly gated production of exactly three 2025 K6N accounts."""
import hashlib,json,shutil
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import scope5c
import bridge5c,freeze5c,numerics5c,parent_audit5c as auth,parent_accounts5c,replay5c,store5c
from registry5c import Key
def digest(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def config(root,design):
 root=Path(root);p=root/'CONFIG_FROZEN.json';v=json.loads(p.read_text());pilot=root/'pilot/INTEGRATED_VERIFIED.json';recovery=root/'pilot/RECOVERY_VERIFIED.json';budget=root/'pilot/STORAGE_BUDGET.json'
 if v.get('status')!='frozen_complete' or v.get('design_sha256')!=design or v.get('inventory')!={'new_accounts':3,'inherited_accounts':18,'aliases':6,'linked_paths':9,'intervals':36} or v.get('screen')!='p20' or v.get('costs')!=0 or v.get('reserved_start_ms')!=numerics5c.STOP:raise ValueError('invalid production configuration')
 for name,path,status in (('pilot_sha256',pilot,'pass_integrated_real_pilot'),('recovery_sha256',recovery,'pass_real_pilot_recovery'),('storage_budget_sha256',budget,'pass_pilot_measured_storage_budget')):
  if v.get(name)!=auth.sha(path) or json.loads(path.read_text()).get('status')!=status:raise ValueError('production prerequisite missing: '+name)
 pr=json.loads(pilot.read_text());rr=json.loads(recovery.read_text());br=json.loads(budget.read_text())
 if pr.get('design_sha256')!=design or set(pr.get('accounts',{}))!=set(numerics5c.POLICIES) or rr.get('design_sha256')!=design or rr.get('pilot_sha256')!=auth.sha(pilot) or rr.get('recovered_matches_pilot') is not True or rr.get('corrupted_commit_rejected') is not True or rr.get('second_resume_new_replays')!=0 or br.get('design_sha256')!=design or br.get('pilot_sha256')!=auth.sha(pilot) or br.get('shortfall_bytes')!=0:raise ValueError('pilot, recovery or storage verification incomplete')
 required=int(br['protected_reserve_bytes'])+int(br['inherited_guard_overhead_bytes'])+int(br['estimated_remaining_peak_bytes']);free=shutil.disk_usage(root).free
 if free<required:raise ValueError(f'production disk shortfall: available={free} required={required} shortfall={required-free}')
 return auth.sha(p)
def run(root,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('physical resource guard required')
 design=freeze5c.verify(root);config_sha=config(root,design);parent=bridge5c.open_parent(root,guard);grid,identity,hashes,exact,simulator=parent.market(3)
 if set(hashes)!={f'2025-{m:02}' for m in range(1,13)}:raise ValueError('2025 bounded grid source inventory')
 lo=int(datetime(2025,1,1,tzinfo=timezone.utc).timestamp()*1000);end=numerics5c.STOP
 _,_,wp=parent_accounts5c.unit(scope5c.parent(root)/'models/fold3/K6','allocator','fold3_K6');w=np.asarray(json.loads(wp.read_text())['weights'],dtype=np.float64)
 if not np.array_equal(w,np.array([.8077384700378316,0.,0.,0.,.19226152996216828,0.],dtype=np.float64)):raise ValueError('2025 frozen allocation mismatch')
 results=[]
 for seed in (42,43,44):
  if guard() is not True:raise RuntimeError('lost physical resource guard')
  key=Key(3,seed,'K6N');folder=scope5c.parent(root)/'forecasts'/f'fold3_e{seed}';_,_,p=parent_accounts5c.unit(folder,'evaluation_forecast',f'fold3_e{seed}')
  with np.load(p,allow_pickle=False) as z:t=z['timestamp'];f=z['experts'];b=z['breakout'];old=z['policies'][:,10]
  probabilities,_=numerics5c.probabilities(f,w,b,old);direction=probabilities[:,1]
  binding={'key':key.name,'design_sha256':design,'config_sha256':config_sha,'parent_forecast_commit_sha256':auth.sha(folder/'COMMIT.json'),'parent_allocation_sha256':auth.sha(wp),'timestamp_sha256':digest(t),'breakout_sha256':digest(b),'direction_sha256':digest(direction),'grid_month_hashes':hashes,'grid_source_identity':list(identity),'lo':lo,'end':end,'annual_guard_end':end,'screen':'p20','costs':0,'scientific_policy':'K6N'}
  target=root/'accounts'/key.name;out=store5c.verify_arrays(target,'phase5c_annual_account',key.name,binding)
  if out is None:
   out=replay5c.replay(key,t,b,direction,grid,exact,simulator);replay5c.validate(key,t,b,direction,grid,exact,out)
   if set(out)==set(replay5c.FIELDS)|{'terminal'}:out={k:out[k] for k in replay5c.FIELDS}
   if set(out)!=set(replay5c.FIELDS) or any(np.asarray(v).dtype.hasobject for v in out.values()):raise ValueError('account schema')
   if guard() is not True:raise RuntimeError('lost resource guard')
   store5c.commit_arrays(target,'phase5c_annual_account',key.name,binding,out,compress=True);saved=store5c.verify_arrays(target,'phase5c_annual_account',key.name,binding);replay5c.compare_recovery(out,saved);out=saved
  replay5c.validate(key,t,b,direction,grid,exact,out)
  results.append({'key':key.name,'account_commit_sha256':auth.sha(target/'COMMIT.json'),'days':len(out['daily'])})
  print(json.dumps({'stage':'production_account','key':key.name,'state':'verified'}),flush=True)
 if len(results)!=3 or sum(x['days'] for x in results)!=1095:raise ValueError('production inventory')
 receipt={'status':'pass_three_new_accounts','design_sha256':design,'config_sha256':config_sha,'accounts':results,'daily_rows':1095,'scope':'2025 K6N only; no new fits'};store5c.put_once(root/'receipts/PRODUCTION_ACCOUNTS.json',store5c.encode(receipt));return receipt
