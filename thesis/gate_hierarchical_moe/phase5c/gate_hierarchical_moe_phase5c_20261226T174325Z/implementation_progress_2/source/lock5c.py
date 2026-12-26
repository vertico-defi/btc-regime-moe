"""Bind all 27 annual logical accounts before accessing evaluation labels."""
import json
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import scope5c
import freeze5c,numerics5c,parent_audit5c as auth,parent_accounts5c,production5c,store5c
from registry5c import Key
def run(root,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('physical resource guard required')
 design=freeze5c.verify(root);config_sha=production5c.config(root,design);prod=root/'receipts/PRODUCTION_ACCOUNTS.json';receipt=json.loads(prod.read_text())
 if receipt.get('status')!='pass_three_new_accounts' or receipt.get('design_sha256')!=design or receipt.get('config_sha256')!=config_sha or len(receipt['accounts'])!=3:raise ValueError('production inventory incomplete')
 bykey={x['key']:x for x in receipt['accounts']};parent_lock=json.loads((scope5c.parent(root)/'receipts/annual/ALL_VERIFIED.json').read_text());parent_records={x['key']:x for x in parent_lock['records']}
 daily=np.empty((1096,3,3),dtype=np.float64);ext=np.empty((3,3,3,5),dtype=np.float64);bounds=(0,365,731,1096);records=[]
 for fold in (1,2,3):
  for seed in (42,43,44):
   if guard() is not True:raise RuntimeError('lost resource guard')
   parent={}
   for policy in ('E1','K6'):
    k=Key(fold,seed,policy);folder=scope5c.parent(root)/'accounts'/k.name;_,_,path=parent_accounts5c.unit(folder,'annual_account',k.name);ref=parent_records[k.name]
    if auth.sha(path)!=ref['account_sha256'] or auth.sha(folder/'COMMIT.json')!=ref['account_commit_sha256']:raise ValueError('inherited account identity')
    with np.load(path,allow_pickle=False) as z:parent[policy]={'daily':z['daily'].copy(),'extrema':z['extrema'].copy()}
   for j,policy in enumerate(numerics5c.POLICIES):
    key=Key(fold,seed,policy)
    if policy=='K6N' and fold<3:out=parent['K6'];origin='authenticated_alias_K6';commit=parent_records[Key(fold,seed,'K6').name]['account_commit_sha256']
    elif policy=='K6N':
     folder=root/'accounts'/key.name;binding=json.loads((folder/'binding.json').read_text());out=store5c.verify_arrays(folder,'phase5c_annual_account',key.name,binding)
     if out is None or binding.get('design_sha256')!=design or binding.get('config_sha256')!=config_sha or auth.sha(folder/'COMMIT.json')!=bykey[key.name]['account_commit_sha256']:raise ValueError('new account identity')
     origin='new_K6N';commit=auth.sha(folder/'COMMIT.json')
    else:out=parent[policy];origin='inherited';commit=parent_records[key.name]['account_commit_sha256']
    d=out['daily'];e=out['extrema'];sl=slice(bounds[fold-1],bounds[fold]);days=bounds[fold]-bounds[fold-1]
    if d.dtype!=np.float64 or d.shape!=(days,) or e.dtype!=np.float64 or e.shape!=(5,) or not np.isfinite(d).all() or not np.isfinite(e).all() or np.any(d<=-1) or abs(float(np.prod(1+d))-float(e[2]))>2e-10:raise ValueError('annual path accounting mismatch')
    daily[sl,seed-42,j]=d;ext[fold-1,seed-42,j]=e;records.append({'key':key.name,'origin':origin,'account_commit_sha256':commit,'days':days})
 dates=np.arange('2023-01-01','2026-01-01',dtype='datetime64[D]');seeds=np.array([42,43,44],dtype=np.int64);policies=np.asarray(numerics5c.POLICIES,dtype='<U3')
 if len(records)!=27 or sum(r['days'] for r in records)!=9864 or sum(r['origin']=='new_K6N' for r in records)!=3 or sum(r['origin']=='authenticated_alias_K6' for r in records)!=6:raise ValueError('logical account inventory')
 binding={'design_sha256':design,'config_sha256':config_sha,'parent_annual_lock_sha256':auth.sha(scope5c.parent(root)/'receipts/annual/ALL_VERIFIED.json'),'production_receipt_sha256':auth.sha(prod),'records':records,'policy_order':list(numerics5c.POLICIES)};folder=root/'numeric/canonical';existing=store5c.verify_arrays(folder,'phase5c_canonical','canonical',binding);arrays={'dates':dates,'seeds':seeds,'policies':policies,'daily':daily,'extrema':ext}
 if existing is None:store5c.commit_arrays(folder,'phase5c_canonical','canonical',binding,arrays,compress=True);existing=store5c.verify_arrays(folder,'phase5c_canonical','canonical',binding)
 if set(existing)!=set(arrays) or any(not np.array_equal(existing[k],v) for k,v in arrays.items()):raise ValueError('canonical commitment mismatch')
 result={'status':'pass_all_account_lock','design_sha256':design,'config_sha256':config_sha,'canonical_commit_sha256':auth.sha(folder/'COMMIT.json'),'accounts':27,'inherited':18,'aliases':6,'new':3,'logical_daily_rows':9864,'inherited_daily_rows':6576,'new_daily_rows':1095,'scope':'evaluation outcomes remain closed'};store5c.put_once(root/'receipts/ACCOUNT_LOCK.json',store5c.encode(result));return result
