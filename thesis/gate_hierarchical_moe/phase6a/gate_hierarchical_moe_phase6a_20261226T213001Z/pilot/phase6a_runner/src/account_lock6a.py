"""Lock all independently validated annual accounts before E outcome scoring."""
import hashlib,json
from pathlib import Path
import scope6a
import numpy as np
import analysis6a,production6a,store6a
from registry6a import KEYS,POLICIES
ROOT=Path(__file__).resolve().parents[2]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 design,config=production6a.configuration();receipt=ROOT/'receipts/PRODUCTION_ACCOUNTS.json';r=json.loads(receipt.read_text())
 if r.get('status')!=scope6a.status('pass_45_new_annual_accounts') or r.get('design_sha256')!=design or r.get('config_sha256')!=config or len(r.get('accounts',[]))!=45:raise ValueError('verified annual inventory missing')
 records={x['key']:x for x in r['accounts']}
 if set(records)!={key.name for key in KEYS}:raise ValueError('annual account keys')
 daily=np.empty((1096,3,5),dtype=np.float64);extrema=np.empty((3,3,5,5),dtype=np.float64);bounds=(0,365,731,1096)
 for key in KEYS:
  if guard() is not True:raise RuntimeError('lost resource guard')
  folder=ROOT/'accounts'/key.name;binding=json.loads((folder/'binding.json').read_text());commit=folder/'COMMIT.json'
  if sha(commit)!=records[key.name]['commit_sha256'] or binding.get('design_sha256')!=design or binding.get('config_sha256')!=config or binding.get('key')!=key.name or binding.get('forecast_commit_sha256')!=sha(ROOT/'forecasts'/f'fold{key.fold}'/'COMMIT.json'):raise ValueError('account binding '+key.name)
  out=store6a.verify_arrays(folder,'phase6a_annual_account',key.name,binding);sl=slice(bounds[key.fold-1],bounds[key.fold]);yi=key.fold-1;si=key.seed-42;pi=POLICIES.index(key.policy)
  if out is None or out['daily'].shape!=(bounds[key.fold]-bounds[key.fold-1],) or out['extrema'].shape!=(5,) or abs(np.prod(1+out['daily'])-out['extrema'][2])>2e-10:raise ValueError('annual compounding '+key.name)
  daily[sl,si,pi]=out['daily'];extrema[yi,si,pi]=out['extrema']
 analysis6a.linked(daily,extrema)
 dates=np.arange('2023-01-01','2026-01-01',dtype='datetime64[D]');binding={'design_sha256':design,'config_sha256':config,'production_receipt_sha256':sha(receipt),'axis_order':['date','seed','policy'],'policy_order':list(POLICIES),'seeds':[42,43,44]};folder=ROOT/'numeric/canonical';arrays={'daily':daily,'extrema':extrema,'dates':dates,'seeds':np.asarray((42,43,44),dtype=np.int64),'policies':np.asarray(POLICIES)};prior=store6a.verify_arrays(folder,'phase6a_canonical','canonical',binding)
 if prior is None:store6a.commit_arrays(folder,'phase6a_canonical','canonical',binding,arrays,compress=True);prior=store6a.verify_arrays(folder,'phase6a_canonical','canonical',binding)
 if set(prior)!=set(arrays) or any(not np.array_equal(prior[k],arrays[k]) for k in arrays):raise ValueError('canonical account recovery mismatch')
 value={'status':scope6a.status('pass_all_45_accounts_locked'),'design_sha256':design,'config_sha256':config,'canonical_commit_sha256':sha(folder/'COMMIT.json'),'annual_accounts':45,'linked_accounts':15,'daily_records':16440,'evaluation_scoring_unlocked':True};store6a.put_once(ROOT/'receipts/ACCOUNT_LOCK.json',store6a.encode(value));return value
