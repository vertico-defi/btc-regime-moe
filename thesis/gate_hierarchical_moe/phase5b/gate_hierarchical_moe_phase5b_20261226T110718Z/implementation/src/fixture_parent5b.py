"""Small, isolated synthetic parent inputs for the connected rehearsal only."""
import hashlib,importlib,json,sys
from collections import namedtuple
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import models5b,parent5b,receipt5b,replay5b,store5b,training5b
from registry5b import Key
PRODUCTION=Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase5b_20261226T110718Z'
DAY=86400000
def _ms(y,m,d=1):return int(datetime(y,m,d,tzinfo=timezone.utc).timestamp()*1000)
def _save(path,**arrays):
 import io
 b=io.BytesIO();np.savez_compressed(b,**arrays);store5b.put_once(path,b.getvalue())
class PriorKey:
 def __init__(self,fold,e,g,condition,arm):self.fold=fold;self.e=e;self.g=g;self.condition=condition;self.arm=arm
class FixtureParent:
 def __init__(self,root,guard):
  self.root=Path(root).resolve(strict=True);self.guard=guard
  if receipt5b._scope(self.root)!='synthetic' or not guard():raise ValueError('guarded synthetic fixture required')
  replay5b.CLOCK_LENGTH=(72,72,72)
  self.src=PRODUCTION.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z/phase4a_runner/src';parent=self.src.parents[1];m=parent/'CODE_MANIFEST.json'
  if parent5b.sha(m)!='ae927d873d9480b73234b341ecb923d7de882c0339a5ec21367b12e2516d08d5':raise ValueError('fixture simulator manifest')
  manifest=json.loads(m.read_text())
  for name in ('replay4a','replay3d','simulator'):
   if parent5b.sha(self.src/(name+'.py'))!=manifest['src/'+name+'.py']:raise ValueError('fixture simulator source changed')
  sys.path.insert(0,str(self.src))
  try:
   self.adapter=importlib.import_module('replay4a');reference=importlib.import_module('simulator')
   if Path(self.adapter.__file__).resolve()!=self.src/'replay4a.py' or Path(reference.__file__).resolve()!=self.src/'simulator.py':raise ValueError('fixture simulator module')
  finally:sys.path.remove(str(self.src))
  self.grids={}
 def _guard(self):
  if self.guard() is not True:raise RuntimeError('fixture guard lost')
 def prepare(self):
  self._guard();root=self.root;times=[]
  for year in range(2022,2026):
   for month in range(1,13):
    t=np.array([_ms(year,month,day) for day in (1,9,17,25,26,27)],dtype=np.int64);sign=np.where((np.arange(len(t))+month+year)%2==0,1.,-1.);X=np.zeros((len(t),9));U=np.zeros((len(t),8));L=np.zeros((len(t),8));X[:,0]=sign;X[:,2]=1.2*sign;X[:,3]=.8*sign;U[:,0]=.1*sign;U[:,1]=2*sign;U[:,2]=sign;U[:,4]=.5;U[:,6]=.6;L[:,0]=.3*sign;L[:,5]=-.1*sign;L[:,6]=.2;L[:,7]=-.01;S=models5b.signals(X,U,L);name=f'{year:04d}-{month:02d}';raw=root/'synthetic_parent/features'/f'{name}.npz';_save(raw,timestamp=t,X=X,U=U,L=L);out=root/'features'/f'{name}.npz';_save(out,timestamp=t,**{f'signal_fold{f}':S for f in (1,2,3)});receipt={'status':'verified','scope':'synthetic-only','output_sha256':parent5b.sha(out)};store5b.put_once(root/'receipts/features'/f'{name}.json',store5b.encode(receipt));times.append(t)
  all_t=np.concatenate(times)
  for fold in (1,2,3):
   end=_ms(2022+fold,1);t=all_t[all_t+training5b.PURGE<end];observed=np.ones(len(t),bool);sign=np.array([1. if (datetime.fromtimestamp(int(v)/1000,timezone.utc).month+datetime.fromtimestamp(int(v)/1000,timezone.utc).year+(0 if datetime.fromtimestamp(int(v)/1000,timezone.utc).day in (1,17,26) else 1))%2==0 else -1. for v in t]);outcome=np.where(sign>0,1,2).astype('i1');masks={name:(t>=lo)&(t+training5b.PURGE<hi) for name,(lo,hi) in training5b.bounds(fold).items()};path=root/'labels'/f'fold{fold}.npz';_save(path,timestamp=t,observed=observed,outcome=outcome,**masks);store5b.put_once(root/'receipts'/f'training_labels_fold{fold}.json',store5b.encode({'status':'pass_pre_evaluation_label_join','scope':'synthetic-only','fold':fold,'E_outcomes_accessed':False,'output_sha256':parent5b.sha(path)}))
  for fold in (1,2,3):
   t=np.concatenate([np.load(root/'features'/f'{2022+fold}-{m:02d}.npz',allow_pickle=False)['timestamp'] for m in range(1,13)])
   for seed in (42,43,44):
    b=np.full(len(t),.1);b[0]=.21+(seed-42)*.01;P1=np.full((len(t),4),.65);P3=np.full((len(t),4),.62);path=root/'synthetic_parent/forecasts'/f'fold{fold}_e{seed}.npz';_save(path,timestamp=t,B=b,P_B1=P1,P_B3=P3)
  store5b.put_once(root/'receipts/feature_audit.json',store5b.encode({'status':'pass_synthetic_feature_audit','scope':'synthetic-only','months':48,'rows':len(all_t)}));store5b.put_once(root/'receipts/label_audit.json',store5b.encode({'status':'pass_synthetic_label_audit','scope':'synthetic-only','folds':3,'future_labels_accessed':False}));return True
 def pin(self,key,kind):
  self._guard()
  if kind!='forecasts':raise ValueError('fixture pin kind')
  return parent5b.sha(self.root/'synthetic_parent/forecasts'/f'fold{key.fold}_e{key.e}.npz')
 def evaluation(self,key):
  self._guard();path=self.root/'synthetic_parent/forecasts'/f'fold{key.fold}_e{key.e}.npz'
  with np.load(path,allow_pickle=False) as z:return namedtuple('Evaluation','t b')(z['timestamp'].copy(),z['B'].copy())
 def legacy_banks(self,fold,seed):
  with np.load(self.root/'synthetic_parent/forecasts'/f'fold{fold}_e{seed}.npz',allow_pickle=False) as z:return z['P_B1'].copy(),z['P_B3'].copy()
 def legacy(self,key,t,b):
  old=self.evaluation(PriorKey(key.fold,key.seed,key.seed,'X1','A'))
  if not np.array_equal(old.t,t) or not np.array_equal(old.b,b):raise ValueError('fixture legacy clock')
  P1,P3=self.legacy_banks(key.fold,key.seed);p=np.sum((P1 if key.policy=='OP' else P3)*.25,axis=1);return p,1.,self.pin(PriorKey(key.fold,key.seed,key.seed,'X1','A'),'forecasts')
 def legacy_streams(self,fold,seed,data):
  banks={};hashes={}
  for bank in ('B1','B3'):
   v={}
   for part in ('B_fit','B_validation'):
    d=data[part];v['t_'+part]=d['t'];base=np.where(d['S'][:,0]>0,.65,.35);v['p_'+part]=np.tile(base[:,None],(1,4))
   banks[bank]=v;h=hashlib.sha256(b''.join(np.ascontiguousarray(v[k]).tobytes() for k in sorted(v))).hexdigest();hashes[bank]={'synthetic_arrays_sha256':h}
  return banks,hashes
 def posterior(self,fold):
  self._guard();t=np.concatenate([np.load(self.root/'features'/f'{y:04d}-{m:02d}.npz',allow_pickle=False)['timestamp'] for y in range(2022,2026) for m in range(1,13)]);q=np.tile(np.array([.1,.1,.1,.1,.1,.5]),(len(t),1));digest=hashlib.sha256(t.tobytes()+q.tobytes()).hexdigest();return t,q,{'scope':'synthetic-only','filtered_sha256':digest,'highest_volatility_state':5}
 def labels(self,t,lo,end,e_start):
  self._guard();t=np.asarray(t);take=(t>=lo)&(t+training5b.PURGE<end);ts=t[take];out=[]
  for v in ts:
   dt=datetime.fromtimestamp(int(v)/1000,timezone.utc);idx=(1,9,17,25,26,27).index(dt.day);out.append(1 if (idx+dt.month+dt.year)%2==0 else 2)
  y=np.asarray(out,dtype='i1');obs=np.ones(len(ts),bool);h=hashlib.sha256(ts.tobytes()+y.tobytes()).hexdigest();return {'timestamp':ts,'observed':obs,'outcome':y,'prefix_sha256':h,'prefix_bytes':int(ts.nbytes+y.nbytes)}
 def _label_unchanged(self):self._guard()
 def market(self,fold):
  self._guard()
  if fold not in (1,2,3):raise ValueError('fixture fold')
  if fold not in self.grids:
   lo=_ms(2022+fold,1);end=_ms(2023+fold,1);path=self.root/'synthetic_parent'/f'grid_fold{fold}.bin';path.parent.mkdir(parents=True,exist_ok=True);count=(end-lo)//100
   if not path.exists():
    with path.open('xb') as f:f.truncate(count*8)
    g=np.memmap(path,dtype='<f8',mode='r+',shape=(count,));g[:DAY//100]=100.;g[2:4]=100.6;g[::DAY//100]=100.
    t=self.evaluation(PriorKey(fold,42,42,'X1','A')).t;g[(t-lo)//100]=100.;g.flush();del g
   g=np.memmap(path,dtype='<f8',mode='r',shape=(count,));st=path.stat();identity=(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns);hashes={f'{2022+fold}-{m:02d}':hashlib.sha256(f'synthetic-grid-{fold}-{m}'.encode()).hexdigest() for m in range(1,13)};self.grids[fold]=(g,identity,hashes)
  grid,identity,hashes=self.grids[fold]
  def exact(*args):raise ValueError('fixture price unexpectedly at exact barrier')
  return grid,identity,hashes,exact,self._replay
 def _replay(self,t,b,p,eligible,native,screen,lo,end,grid,exact,arm,*,guard_end=None):
  """Use the original simulator on day one; prove all later origins idle."""
  self._guard();t=np.asarray(t);b=np.asarray(b);p=np.asarray(p);within=t<lo+DAY
  if np.any(b[~within]>=.2) or not within.any() or np.any(~np.isfinite(grid[(t-lo)//100])):raise ValueError('fixture idle-suffix precondition')
  first=self.adapter.account(t[within],b[within],p[within],eligible[within],native,screen,lo,lo+DAY,grid[:DAY//100],exact,arm,guard_end=guard_end);days=(end-lo)//DAY;n=int(within.sum());total=len(t);cash=float(first['terminal']);out=dict(first)
  for name,dtype,fill in (('available',bool,True),('calls','i1',0),('orders',bool,False),('position','i1',0),('pending','i1',0),('scheduled',bool,True),('equity','f8',cash)):
   suffix=np.full(total-n,fill,dtype=dtype)
   if name=='scheduled':suffix=t[n:]+training5b.PURGE<guard_end
   out[name]=np.concatenate((first[name],suffix))
  out['midnight']=np.r_[first['midnight'],np.full(days-1,cash)];out['midnight_quote']=np.r_[np.ones(days,bool),False];out['daily']=out['midnight'][1:]/out['midnight'][:-1]-1
  return out
 def account(self,key):
  folder=self.root/'synthetic_parent/accounts'/key.name;binding=json.loads((folder/'binding.json').read_text());v=store5b.verify_arrays(folder,'fixture_inherited',key.name,binding)
  if v is None or binding.get('scope')!='synthetic-only':raise ValueError('fixture inherited account missing')
  return v
 def prepare_control(self,key):
  self._guard();E=self.evaluation(PriorKey(key.fold,key.seed,key.seed,'X1','A'));p,_,source=self.legacy(key,E.t,E.b);grid,identity,hashes,exact,sim=self.market(key.fold);binding={'scope':'synthetic-only','key':key.name,'forecast_sha256':source,'grid_source_identity':list(identity),'grid_month_hashes':hashes};folder=self.root/'synthetic_parent/accounts'/key.name;out=store5b.verify_arrays(folder,'fixture_inherited',key.name,binding)
  if out is None:
   out=sim(E.t,E.b,p,np.ones(len(E.t),bool),.2,'p20',_ms(key.year,1),_ms(key.year+1,1),grid,exact,'F',guard_end=_ms(key.year+1,1));replay5b.validate(key,E.t,E.b,p,grid,exact,out);store5b.commit_arrays(folder,'fixture_inherited',key.name,binding,{n:out[n] for n in replay5b.FIELDS},compress=True)
  replay5b.validate(key,E.t,E.b,p,grid,exact,out);return binding
