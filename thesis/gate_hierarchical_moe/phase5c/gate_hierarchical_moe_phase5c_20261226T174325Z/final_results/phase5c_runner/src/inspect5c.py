"""Guarded private historical inspection of Phase 5C decisions."""
import argparse,json,sys
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import numpy as np
import numerics5c,parent_audit5c as auth,parent_accounts5c,scope5c,store5c
def parse(argv):
 p=argparse.ArgumentParser();p.add_argument('--year',type=int,choices=(2023,2024,2025),required=True);p.add_argument('--seed',type=int,choices=(42,43,44),required=True);p.add_argument('--policy',choices=numerics5c.POLICIES,required=True);p.add_argument('--event',choices=('entry','changed-call','veto','blocked','timeout','all'),default='all');p.add_argument('--last',type=int,default=10);p.add_argument('--timestamp');p.add_argument('--synthetic',action='store_true');a=p.parse_args(argv)
 if not 1<=a.last<=100:raise ValueError('last must be between 1 and 100')
 a.timestamp_ms=None
 if a.timestamp:
  dt=datetime.fromisoformat(a.timestamp.replace('Z','+00:00'))
  if dt.tzinfo is None or dt.utcoffset()!=timezone.utc.utcoffset(dt):raise ValueError('timestamp must be UTC')
  ms=int(dt.timestamp()*1000)
  if ms>=numerics5c.STOP:raise ValueError('reserved 2026 timestamp is forbidden')
  if dt.year!=a.year or ms%60000 or dt.microsecond:raise ValueError('timestamp must be a minute in the selected year')
  a.timestamp_ms=ms
 return a
def load_account(folder,kind,key):
 _,_,path=parent_accounts5c.unit(folder,kind,key)
 with np.load(path,allow_pickle=False) as z:return {x:z[x] for x in z.files}
def main(argv=None):
 global ROOT
 a=parse(sys.argv[1:] if argv is None else argv)
 if not auth.guarded():raise RuntimeError('physical resource guard required')
 ROOT=scope5c.from_environment()
 fold=a.year-2022;lo=int(datetime(a.year,1,1,tzinfo=timezone.utc).timestamp()*1000);end=int(datetime(a.year+1,1,1,tzinfo=timezone.utc).timestamp()*1000)
 if a.synthetic:
  if (a.year,a.seed)!=(2024,42):raise ValueError('synthetic inspector scope')
  t=np.array([lo,lo+60000,lo+120000],dtype=np.int64);f=np.array([[.6,.5,.5,.5,.7,.5],[.4,.5,.5,.5,.3,.5],[.5]*6],dtype=np.float64);w=np.array([.8,0,0,0,.2,0],dtype=np.float64);b=np.array([.2,.2,0.],dtype=np.float64);arch=np.sum(f*w,axis=1);arch[np.all(f==.5,axis=1)]=.5;accounts=None
 else:
  if a.year==2025:
   if not (ROOT/'DESIGN_FROZEN.json').is_file():raise ValueError('2025 control inspection requires the frozen design')
   lock=ROOT/'receipts/ACCOUNT_LOCK.json'
   if not lock.is_file() or json.loads(lock.read_text()).get('status')!='pass_all_account_lock':raise ValueError('2025 control inspection requires all accounts locked')
  receipt=ROOT/'receipts'/f'PARENT_GRID_F{fold}.json'
  if not receipt.is_file() or json.loads(receipt.read_text()).get('status')!='pass_parent_grid_validation':raise ValueError('inherited account grid verification required')
  parent=scope5c.parent(ROOT);folder=parent/'forecasts'/f'fold{fold}_e{a.seed}';_,_,path=parent_accounts5c.unit(folder,'evaluation_forecast',f'fold{fold}_e{a.seed}')
  with np.load(path,allow_pickle=False) as z:t=z['timestamp'];f=z['experts'];b=z['breakout'];arch=z['policies'][:,10]
  _,_,wp=parent_accounts5c.unit(parent/'models'/f'fold{fold}'/'K6','allocator',f'fold{fold}_K6');w=np.asarray(json.loads(wp.read_text())['weights'],dtype=np.float64)
  accounts={}
  for policy in ('E1','K6'):
   key=f'fold{fold}_e{a.seed}_{policy}_p20';accounts[policy]=load_account(parent/'accounts'/key,'annual_account',key)
  if a.year<2025:accounts['K6N']=accounts['K6']
  else:
   key=f'fold{fold}_e{a.seed}_K6N_p20';folder=ROOT/'accounts'/key;binding=json.loads((folder/'binding.json').read_text());value=store5c.verify_arrays(folder,'phase5c_annual_account',key,binding)
   if value is None or binding.get('design_sha256')!=auth.sha(ROOT/'DESIGN_FROZEN.json'):raise ValueError('unverified K6N account')
   accounts['K6N']=value
 out,joint=numerics5c.probabilities(f,w,b,arch);calls=np.column_stack([numerics5c.calls(t,b,out[:,i],end) for i in range(3)]);idx=numerics5c.POLICIES.index(a.policy);mask=np.ones(len(t),dtype=bool)
 if accounts is not None:
  for j,policy in enumerate(numerics5c.POLICIES):
   if not np.array_equal(accounts[policy]['calls'],calls[:,j]):raise ValueError('saved account calls differ from reconstructed forecasts')
  selected=accounts[a.policy];trades_by_policy={p:{int(r['index']):r for r in accounts[p]['trades']} for p in numerics5c.POLICIES}
  if a.event in ('entry','timeout'):
   mask[:]=False
   for r in selected['trades']:
    if a.event=='entry' or str(r['reason'])=='timeout':mask[int(r['index'])]=True
  elif a.event=='blocked':mask=(calls[:,idx]!=0)&~selected['available']
 else:
  trades_by_policy={}
  if a.event in ('entry','timeout','blocked'):mask[:]=False
 if a.event=='changed-call':mask=np.any(calls!=calls[:,:1],axis=1)
 elif a.event=='veto':mask=((calls[:,0]!=0)&(calls[:,1]==0))|((calls[:,1]!=0)&(calls[:,2]==0))
 if a.timestamp_ms is not None:
  i=int(np.searchsorted(t,a.timestamp_ms))
  if i>=len(t) or int(t[i])!=a.timestamp_ms:raise ValueError('timestamp absent from authenticated clock')
  indices=[i] if mask[i] else []
 else:indices=np.flatnonzero(mask)[-a.last:].tolist()
 rows=[]
 for i in indices:
  record={'utc':datetime.fromtimestamp(int(t[i])/1000,timezone.utc).isoformat(),'breakout_probability':float(b[i]),'E1_probability':float(f[i,0]),'E5_probability':float(f[i,4]),'weights':w.tolist(),'direction_probabilities':dict(zip(numerics5c.POLICIES,map(float,out[i]))),'joint_probabilities':{p:joint[i,j].tolist() for j,p in enumerate(numerics5c.POLICIES)},'raw_calls':dict(zip(numerics5c.POLICIES,map(int,calls[i]))),'portfolios':None,'trades':None}
  if accounts is not None:
   record['portfolios']={};record['trades']={}
   for policy,q in accounts.items():
    record['portfolios'][policy]={k:(bool(q[k][i]) if q[k].dtype==np.bool_ else float(q[k][i]) if q[k].dtype.kind=='f' else int(q[k][i])) for k in ('available','orders','position','pending','equity')};trade=trades_by_policy[policy].get(i)
    record['trades'][policy]=None if trade is None else {'entry_utc':datetime.fromtimestamp(int(trade['entry'])/1000,timezone.utc).isoformat(),'exit_utc':datetime.fromtimestamp(int(trade['exit'])/1000,timezone.utc).isoformat(),'side':int(trade['side']),'exit_reason':str(trade['reason']),'gross_return':float(trade['ret'])}
  rows.append(record)
 print(json.dumps({'scope':'synthetic-only' if a.synthetic else 'private pre-2026 historical decisions','year':a.year,'seed':a.seed,'policy':a.policy,'event':a.event,'count':len(rows),'module_origins':{'inspector':str(Path(__file__).resolve()),'numerics':str(Path(numerics5c.__file__).resolve()),'parent_audit':str(Path(auth.__file__).resolve()),'parent_accounts':str(Path(parent_accounts5c.__file__).resolve()),'interpreter':str(Path(sys.executable).resolve())},'rows':rows},sort_keys=True,allow_nan=False,indent=2))
if __name__=='__main__':main()
