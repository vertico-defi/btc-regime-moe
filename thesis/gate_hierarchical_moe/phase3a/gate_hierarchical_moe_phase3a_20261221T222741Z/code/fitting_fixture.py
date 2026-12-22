"""Synthetic fitting/routing/replay through the driver's fit stage.

Uses isolated synthetic data and adapters, while fit_core, routing and account
replay are genuine. This does not establish historical input provenance or test
all real bank/allocator file adapters.
"""
import json,tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
import torch
import bank,allocators,compile_streams,phase3a_driver,routing
from constant_gate import fit_constant
from fit_core import fit
from paths import run_account
from phase1_models_ref import calibrate

def train(root):
 root=Path(root).resolve()
 if Path(tempfile.gettempdir()).resolve() not in root.parents:raise ValueError('fixture root must be a new system temporary directory')
 root.mkdir(parents=True,exist_ok=False);rng=np.random.default_rng(42);x=rng.normal(size=(38,9));h=x[:,:5];y=rng.integers(0,2,38).astype(float);state={};called=[]
 def fit_one(name,train,val):
  model,record=fit(1,42,name,train,val,fingerprint='synthetic-integration',checkpoint_dir=root/'fits'/name,max_epochs=3,batch_size=8)
  if record['final_epoch']!=3:raise ValueError('synthetic fit incomplete')
  return model
 def fit_bank(fold,seed):
  called.append('bank');state['experts']={name:fit_one(name,(x[:30],y[:30]),(x[30:],y[30:])) for name in ('E1','E2','E3','E4','S')}
 def forecasts(fold,seed):
  called.append('forecasts')
  with torch.no_grad():state['logits']=np.column_stack([state['experts'][name](torch.from_numpy(x)).numpy().ravel() for name in ('E1','E2','E3','E4')]);state['bank']=1/(1+np.exp(-state['logits']))
 def fit_allocators(fold,seed):
  called.append('allocators');z=state['logits'];state['K']=fit_constant(z[:30],y[:30])['weights'];state['gates']={name:fit_one(name,(h[:30],y[:30],z[:30]),(h[30:],y[30:],z[30:])) for name in ('A','N')}
 def compile_routed(fold,seed):
  called.append('streams');state['wa']=routing.weights(state['gates']['A'],h);state['wn']=routing.weights(state['gates']['N'],h)
  with torch.no_grad():single=torch.sigmoid(state['experts']['S'](torch.from_numpy(x))).numpy().ravel()
  state['prob'],state['group'],state['ties']=routing.streams(state['bank'],single,np.full(len(x),.5),state['wa'],state['wn'],state['K'])
 def calibration(fold,seed):
  called.append('calibrate_C');state['calibration']=calibrate(state['prob']['N'][:30],y[:30],intercept=False,penalty=1e-4)
 def e_stage(fold,seed):called.append('compile_E')
 with patch.object(phase3a_driver.paths,'status',lambda *args,**kw:None),patch.object(bank,'fit_bank',fit_bank),patch.object(bank,'build_forecasts',forecasts),patch.object(allocators,'fit_allocators',fit_allocators),patch.object(compile_streams,'compile_streams',compile_routed),patch.object(compile_streams,'calibrate_C',calibration),patch.object(compile_streams,'compile_E',e_stage):phase3a_driver.fit(1,42)
 if called!=['bank','forecasts','allocators','streams','calibrate_C','compile_E']:raise ValueError('incorrect driver dependency order')
 np.savez(root/'routed_fixture.npz',P=state['bank'],h=h,weight_A=state['wa'],weight_N=state['wn'],weight_K=state['K'],group=state['group'],**{'p_'+name:p for name,p in state['prob'].items()})
 obj={'fixture_only':True,'status':'pass','driver_fit_stage_calls':called,'actual_fits':7,'actual_router':'pass','limitations':['synthetic adapters replace historical bank and allocation data loading']}
 (root/'TRAIN_FIXTURE.json').write_text(json.dumps(obj,indent=2)+'\n');return obj

def _spec(root,fold,arm):
 with np.load(Path(root)/'routed_fixture.npz',allow_pickle=False) as z:
  probs=np.resize(z['p_'+arm],1440);group=np.resize(z['group'],1440)
 # Preserve first half-hour learned probabilities and ensure all positions are flat well before the boundary.
 probs[30:]=.5;probs[1]=.7
 lo=int(np.datetime64(f'{2022+fold}-01-01T00:00:00','ms').astype('int64'));hi=lo+86400000;guard=int(np.datetime64(f'{2023+fold}-01-01T00:00:00','ms').astype('int64'));t=np.arange(lo,hi,60000,dtype=np.int64);grid=np.full(864000,100.);grid[775:]=101.;b=np.full(len(t),.4)
 return dict(pilot=False,lo=lo,hi=hi,guard_end=hi,t=t,b=b,p=probs,groups=group,grid=grid,cutoff=.15,decimal_direction=lambda a,b:0)

def pilot(root):
 root=Path(root);kw=_spec(root,1,'U');kw['pilot']=True;kw['guard_end']=1704067200000;key=(1,42,'U');ref,trace,receipt,_=run_account(root/'pilot'/'continuous',key,'synthetic-pilot',**kw)
 try:run_account(root/'pilot'/'restart',key,'synthetic-pilot',interrupt_after_trace=True,**kw)
 except InterruptedError:pass
 else:raise ValueError('interruption not raised')
 r,tr,_,_=run_account(root/'pilot'/'restart',key,'synthetic-pilot',**kw)
 for k in ('trades','events','daily_returns','turnover','equity'):
  if ref[k]!=r[k]:raise ValueError('recovery differs '+k)
 for k in trace:
  if not np.array_equal(trace[k],tr[k]):raise ValueError('recovery trace differs '+k)
 obj={'fixture_only':True,'status':'pass','actual_pilot_replay':True,'interruption_recovery':'pass','trades':len(ref['trades'])}
 (root/'PILOT_FIXTURE.json').write_text(json.dumps(obj,indent=2)+'\n');return obj

def production(root):
 root=Path(root);count=0
 for fold in (1,2,3):
  for seed in (42,43,44):
   for arm in routing.ARMS:
    kw=_spec(root,fold,arm);key=(fold,seed,arm);r,tr,receipt,_=run_account(root/f'accounts/fold{fold}_seed{seed}'/arm,key,'synthetic-production',**kw)
    if receipt['status']!='pass' or not len(r['trades']):raise ValueError('synthetic account replay failed')
    count+=1
 if count!=90:raise ValueError('fixture production matrix incomplete')
 obj={'fixture_only':True,'status':'pass','actual_account_replays':count,'independent_account_keys':True}
 (root/'PRODUCTION_FIXTURE.json').write_text(json.dumps(obj,indent=2)+'\n');return obj

def run(root):
 return {'train':train(root),'pilot':pilot(root),'production':production(root)}
