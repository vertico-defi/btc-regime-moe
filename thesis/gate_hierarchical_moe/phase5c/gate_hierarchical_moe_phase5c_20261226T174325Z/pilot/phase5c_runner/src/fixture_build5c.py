"""Create genuine synthetic predecessor accounts for the isolated rehearsal."""
import hashlib,json,os
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import bridge5c,fixture_parent5c,numerics5c,parent_audit5c as auth,replay5c,scope5c,store5c,trade5c
from registry5c import Key
DAY=86400000
def unit(folder,kind,key,payload):
 binding={'design_sha256':'synthetic-only','scope':'synthetic_only','key':key};store5c.commit(folder,kind,key,binding,payload)
def arrays(folder,kind,key,data):
 binding={'design_sha256':'synthetic-only','scope':'synthetic_only','key':key};store5c.commit_arrays(folder,kind,key,binding,data,compress=True)
def create(root,guard):
 root=Path(root).resolve(strict=True)
 if not scope5c.fixture(root) or guard() is not True:raise ValueError('synthetic-only guarded fixture required')
 base=root/'synthetic_parent';(base/'grids').mkdir(mode=0o700,parents=True,exist_ok=True);parent=fixture_parent5c.Parent(root,guard);account=parent.simulator();records=[];daily=np.empty((1096,3,3),dtype=np.float64);loss=np.zeros_like(daily);count=np.zeros((1096,3),dtype=np.int64);bound=(0,365,731,1096);trade_summaries=[]
 for fold in (1,2,3):
  if guard() is not True:raise RuntimeError('lost resource guard')
  year=2022+fold;lo=int(datetime(year,1,1,tzinfo=timezone.utc).timestamp()*1000);end=int(datetime(year+1,1,1,tzinfo=timezone.utc).timestamp()*1000);size=(end-lo)//100*8;path=base/'grids'/f'{year}.bin';prefix_slots=7*DAY//100
  # Share the already verified *synthetic* 365-day read-only fixture grid.
  # This is never a historical or production input and avoids duplicating its
  # sparse 2 GiB allocation while retaining the original rehearsal evidence.
  previous=auth.ROOT/'receipts/SYNTHETIC_REHEARSAL.json'
  if fold in (1,3) and previous.is_file():
   old=json.loads(previous.read_text());prior=Path(old['fixture_root']);scope5c.fixture(prior)
   if old.get('status')!='pass_connected_synthetic_rehearsal' or old.get('scope')!='synthetic_only':raise ValueError('unverified reusable synthetic grid')
   src=prior/'synthetic_parent/grids/2025.bin';meta=json.loads((prior/'synthetic_parent/grids/2025.json').read_text())
   if src.is_symlink() or src.stat().st_size!=size or meta.get('scope')!='synthetic_only':raise ValueError('invalid synthetic grid')
   with src.open('rb') as f:
    if hashlib.sha256(f.read(prefix_slots*8)).hexdigest()!=meta['prefix_sha256']:raise ValueError('synthetic grid prefix mismatch')
   os.link(src,path,follow_symlinks=False)
  else:
   with path.open('xb') as f:f.truncate(size)
   grid=np.memmap(path,dtype='<f8',mode='r+',shape=(size//8,));step=np.arange(prefix_slots,dtype=np.float64);grid[:prefix_slots]=100.*(1.+.012*np.sin(2*np.pi*step/24000.));grid[prefix_slots::600]=100.;grid.flush();del step,grid
  with path.open('rb') as f:prefix_sha=hashlib.sha256(f.read(prefix_slots*8)).hexdigest()
  (base/'grids'/f'{year}.json').write_text(json.dumps({'scope':'synthetic_only','size':size,'materialized_prefix_bytes':prefix_slots*8,'prefix_sha256':prefix_sha},sort_keys=True)+'\n')
  grid,_,_,exact,_=parent.market(fold);w=np.asarray(([1.,0,0,0,0,0] if fold<3 else [.8077384700378316,0,0,0,.19226152996216828,0]),dtype=np.float64);unit(base/'models'/f'fold{fold}'/'K6','allocator',f'fold{fold}_K6',{'weights':w.tolist()});unit(base/'models'/f'fold{fold}'/'S','single_selection',f'fold{fold}_S',{'single_expert':1})
  n=(516535,506530,522725)[fold-1];t=lo+60000*np.arange(n,dtype=np.int64);active=t<lo+3*DAY;x=np.arange(int(active.sum()),dtype=np.float64);f=np.full((n,6),.5,dtype=np.float64);f[active,0]=.5+.08*np.sin(x/11.);f[active,4]=.5+.2*np.cos(x/13.);b=np.zeros(n,dtype=np.float64);b[active]=.2;pk=np.sum(f*w,axis=1);pk[np.all(f==.5,axis=1)]=.5;pol=np.zeros((n,12),dtype=np.float64);pol[:,0]=f[:,0];pol[:,10]=pk
  for seed in (42,43,44):
   if guard() is not True:raise RuntimeError('lost resource guard')
   key=f'fold{fold}_e{seed}';arrays(base/'forecasts'/key,'evaluation_forecast',key,{'timestamp':t,'experts':f,'breakout':b,'policies':pol,'selected':f[:,0]});synthetic_accounts={}
   for policy,index in (('E1',0),('K6',10)):
    k=Key(fold,seed,policy);out=account(t,b,pol[:,index],np.ones(n,bool),.2,'p20',lo,end,grid,exact,'F',guard_end=end);replay5c.validate(k,t,b,pol[:,index],grid,exact,out)
    if set(out)==set(replay5c.FIELDS)|{'terminal'}:out={x:out[x] for x in replay5c.FIELDS}
    folder=base/'accounts'/k.name;arrays(folder,'annual_account',k.name,out);records.append({'key':k.name,'account_sha256':auth.sha(folder/'arrays.npz'),'account_commit_sha256':auth.sha(folder/'COMMIT.json')});synthetic_accounts[policy]=out
   sl=slice(bound[fold-1],bound[fold]);daily[sl,seed-42,0]=synthetic_accounts['E1']['daily'];daily[sl,seed-42,1]=synthetic_accounts['E1']['daily'];daily[sl,seed-42,2]=synthetic_accounts['K6']['daily']
   labels=parent.labels(t,lo,end,end);ts=labels['timestamp'];pos=np.searchsorted(t,ts);y=labels['outcome'];hit=labels['observed']&np.isin(y,(1,2))&(b[pos]>=.2);target=(y[hit]==1).astype(float);aa=np.clip(pk[pos][hit],1e-12,1-1e-12);bb=np.clip(f[pos,0][hit],1e-12,1-1e-12);la=-(target*np.log(aa)+(1-target)*np.log1p(-aa));lb=-(target*np.log(bb)+(1-target)*np.log1p(-bb));day=((ts[hit]-lo)//DAY).astype(int);days=bound[fold]-bound[fold-1];s=np.bincount(day,weights=la-lb,minlength=days);c=np.bincount(day,minlength=days).astype(np.int64);loss[sl,seed-42,2]=s;count[sl,seed-42]=c;arrays(base/'numeric/ll01'/key,'LL01_daily',f'{key}_K6_p20',{'loss_difference_sum':s,'count':c})
   if fold==3:trade_summaries.append({'seed':seed,'pair':trade5c.compare(t,synthetic_accounts['K6'],synthetic_accounts['E1'])})
   print(json.dumps({'stage':'synthetic_fixture_parent','fold':fold,'seed':seed,'state':'verified'}),flush=True)
  parent.grid=None;parent.current=None
  if fold<3:path.unlink() # Only the just-created synthetic grid; prior experiments are untouched.
 (base/'receipts/annual').mkdir(mode=0o700,parents=True,exist_ok=True);(base/'receipts/annual/ALL_VERIFIED.json').write_text(json.dumps({'status':'synthetic_only','records':records},sort_keys=True)+'\n')
 intervals=numerics5c.inference(daily,loss,count,guard);checks=[]
 for L in (7,3,14):
  for metric,name in (('sharpe','SH01'),('log_loss','LL01')):
   q=next(x for x in intervals if (x['window'],x['metric'],x['contrast'],x['block_days'])==('linked',metric,'T',L));checks.append({'metric':name,'block_days':L,'estimate':q['estimate'],'lower':q['lower'],'upper':q['upper'],'defined':q['defined']})
 store5c.put_once(root/'receipts/POSITIVE_CONTROLS.json',store5c.encode({'status':'pass_inherited_statistical_positive_controls','scope':'synthetic_only','linked_checks':checks}));store5c.put_once(root/'receipts/TRADE_POSITIVE_CONTROLS.json',store5c.encode({'status':'pass_inherited_2025_trade_positive_controls','scope':'synthetic_only','cells':trade_summaries}))
 for fold in (1,2,3):store5c.put_once(root/'receipts'/f'PARENT_GRID_F{fold}.json',store5c.encode({'status':'pass_parent_grid_validation','scope':'synthetic_only','fold':fold,'accounts':[x for x in records if x['key'].startswith(f'fold{fold}_')]}))
 result={'status':'pass_synthetic_fixture_inputs','scope':'synthetic_only','accounts':len(records),'expected_2025_hit_counts':count[731:].sum(axis=0).tolist(),'synthetic_parent_lock_sha256':auth.sha(base/'receipts/annual/ALL_VERIFIED.json')};store5c.put_once(root/'receipts/FIXTURE_INPUTS.json',store5c.encode(result));store5c.put_once(root/'receipts/PARENT_METADATA.json',store5c.encode({'status':'synthetic_only_parent','fixture_inputs_sha256':auth.sha(root/'receipts/FIXTURE_INPUTS.json'),'scope':'synthetic_only; not production parent authentication'}));return result
