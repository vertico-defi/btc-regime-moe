"""Synthetic dependency injection through the real Phase 3A evaluator.

No market files, Git access, real experiment outputs or production receipts are touched.
The mocked account adapter is not a substitute for replay/account reader tests.
"""
import json
import copy
import tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
import pandas as pd
import phase3a_evaluate as ev
import engine
from clock import make_parts

def run(root, fitting_root=None):
 root=Path(root).resolve()
 if Path(tempfile.gettempdir()).resolve() not in root.parents:raise ValueError('fixture root must be a new directory under the system temporary directory')
 root.mkdir(parents=True,exist_ok=False);run=root/'run';a=root/'legacy';b=root/'phase2'
 fitting_root=Path(fitting_root).resolve() if fitting_root is not None else None
 if fitting_root is not None:
  if Path(tempfile.gettempdir()).resolve() not in fitting_root.parents:raise ValueError('fitting fixture must be under temporary directory')
  with np.load(fitting_root/'routed_fixture.npz',allow_pickle=False) as z:fitdata={k:z[k] for k in z.files}
  source_accounts={}
  for f in (1,2,3):
   for seed in (42,43,44):
    for arm in ev.ARMS:
     dest=fitting_root/f'accounts/fold{f}_seed{seed}'/arm;mark=engine.get(dest/'COMMIT.json');rp=dest/'COMPLETE.json';acc=engine.get(rp)
     if engine.sha(rp)!=mark['account_sha256'] or engine.sha(dest/'decision_trace.npz')!=acc['trace_sha256']:raise ValueError('synthetic replay account hash mismatch')
     source_accounts[(f,seed,arm)]=(acc,engine.load(dest/'decision_trace.npz'))
 for p in (run/'review',run/'data',run/'calibration',a/'runs/phase1',b/'data',b/'review'):p.mkdir(parents=True,exist_ok=True)
 (run/'CONFIG_FROZEN.json').write_text('{}\n');fp=engine.sha(run/'CONFIG_FROZEN.json')
 (run/'review/production_complete.json').write_text(json.dumps({'status':'pass','config_sha256':fp,'accounts':90}))
 folds=[]
 for year in (2023,2024,2025):
  iso=lambda y:f'{y}-01-01T00:00:00Z'
  folds.append({'A':[iso(year-2),iso(year-1)],'B':[iso(year-1),iso(year)],'C':[iso(year-1),iso(year)],'E':[iso(year),iso(year+1)]})
 (a/'split_manifest.json').write_text(json.dumps({'folds':folds}))
 features=[];labels=[]; streams={}
 for f,split in enumerate(folds,1):
  parts=make_parts(split);af,afhi=parts['A_fit'];bf,bfhi=parts['B_fit'];bv,bvhi=parts['B_validation'];lo,hi=parts['E']
  features.extend([af+60000,af+120000,af+180000,bf+60000,bv+60000]);labels.extend([bf+60000,bv+60000]);et=(lo+np.arange(1440,dtype=np.int64)*60000) if fitting_root is not None else (lo+np.arange(1,5,dtype=np.int64)*86400000);features.extend(et.tolist())
  transform=a/f'runs/phase1/fold{f}_seed42/transforms.json';transform.parent.mkdir(parents=True,exist_ok=True);transform.write_text(json.dumps({'mean':[0,0,0],'std':[1,1,1]}))
  for seed in (42,43,44):
   t=np.array([bf+60000,bv+60000,*et],dtype=np.int64);h=np.zeros((len(t),5));bank=np.full((len(t),4),.5);weights=np.full((len(t),4),.25);p=np.full(len(t),.5)
   if fitting_root is not None:
    ix=np.arange(len(t))%len(fitdata['P']);h=fitdata['h'][ix];bank=fitdata['P'][ix];wa=fitdata['weight_A'][ix];wn=fitdata['weight_N'][ix];wk=fitdata['weight_K']
   else:wa=wn=weights;wk=np.full(4,.25)
   routed={'timestamp':t,'h':h,'P':bank,'weight_A':wa,'weight_N':wn,'weight_K':wk};np.savez(run/f'data/fold{f}_seed{seed}_routed.npz',**routed)
   E={'timestamp':et,'B':np.full(len(et),.4),'P':bank[2:],'h':h[2:],'weight_A':wa[2:],'weight_N':wn[2:],'weight_K':wk,'group':np.zeros(len(et),dtype=np.int8),'ties':np.ones((len(et),4),dtype=bool)}
   if fitting_root is not None:
    ix=np.arange(len(et))%len(fitdata['P']);E.update(P=fitdata['P'][ix],h=fitdata['h'][ix],weight_A=fitdata['weight_A'][ix],weight_N=fitdata['weight_N'][ix],group=source_accounts[(f,seed,'U')][1]['group'],ties=fitdata['P'][ix]==.5)
   for arm in ev.ARMS:E['p_'+arm]=source_accounts[(f,seed,arm)][1]['direction'] if fitting_root is not None else p[2:];cal=run/f'calibration/fold{f}_seed{seed}_{arm}.json';cal.write_text(json.dumps({'calibration':{'slope':1.}}))
   file=run/f'data/fold{f}_seed{seed}_E.npz';np.savez(file,**E);digest=engine.sha(file);file.with_name(file.stem+'_COMMIT.json').write_text(json.dumps({'sha256':digest}));streams[(f,seed)]={'lo':lo,'hi':hi,'guard_end':hi,'timestamp':et,'B':E['B'],'direction':p[2:],'group':E['group'],'probabilities':{arm:E['p_'+arm] for arm in ev.ARMS},'cutoff':.15,'stream_sha256':digest}
 ft=np.array(sorted(set(features)),dtype=np.int64);np.savez(b/'data/development_features.npz',timestamp=ft,log_v=np.linspace(-1,1,len(ft)),T=np.zeros(len(ft)),Z=np.zeros(len(ft)))
 lt=np.array(sorted(set(labels)),dtype=np.int64);np.savez(b/'data/training_labels.npz',timestamp=lt,label_observed=np.ones(len(lt),bool),outcome=np.ones(len(lt),np.int8))
 historical=pd.DataFrame([{'seed':s,'cell':'phase2','arm':arm,'gross_return':0.,'sharpe':np.nan,'max_drawdown_fine':0.,'max_drawdown_daily':0.,'turnover':0} for s in (42,43,44) for arm in ('T','M')]);hist=b/'review/linked_metrics.csv';historical.to_csv(hist,index=False);(b/'review/EVALUATION_COMMIT.json').write_text(json.dumps({'status':'pass','sha256':{'linked_metrics.csv':engine.sha(hist)}}))
 def load_stream(f,s,arm,**kw):
  stream=dict(streams[(f,s)]);stream['direction']=stream.pop('probabilities')[arm];return stream
 def fake_read(dest,key,fingerprint,*,pilot,lo,hi,guard_end,t,b,p,groups,grid,cutoff,decimal_direction):
  f,s,arm=key;days=np.arange(lo//86400000,hi//86400000,dtype=np.int64)
  if fitting_root is not None:
   original,original_tr=source_accounts[(f,s,arm)];r=copy.deepcopy(original);tr={k:v.copy() for k,v in original_tr.items()};delta=lo-r['start'];slot_delta=delta//100;day_delta=delta//86400000;r['start']=lo;r['end']=hi;r['guard_end']=guard_end
   for trade in r['trades']:
    trade['entry_slot']+=slot_delta;trade['exit_slot']+=slot_delta
   for event in r['events']:event[0]+=slot_delta
   for item in r['daily_returns']:item['day']+=day_delta
   previous=r['daily_returns'][-1]['quote_end_valid']
   for day in days[1:]:r['daily_returns'].append({'day':int(day),'return':0.,'quote_start_valid':previous,'quote_end_valid':True});previous=True
   r['fold']=f;r['seed']=s;tr['timestamp']+=delta
   if not np.array_equal(tr['timestamp'],t) or not np.array_equal(tr['direction'],p) or not np.array_equal(tr['group'],groups):raise ValueError('synthetic replay adapter mismatch')
   return r,tr,{'status':'pass'}
  daily=[{'day':int(x),'return':0.,'quote_start_valid':True,'quote_end_valid':True} for x in days]
  r={'complete':True,'fold':f,'seed':s,'arm':arm,'start':lo,'end':hi,'trades':[],'events':[],'turnover':0,'equity':1.,'minimum_equity':1.,'maximum_equity':1.,'maximum_drawdown':0.,'daily_returns':daily,'cash_recovered_days':[]}
  tr={'timestamp':t,'B':b,'direction':p,'group':groups,'scheduled':np.ones(len(t),bool),'flat_opportunity':np.ones(len(t),bool),'order':np.zeros(len(t),bool),'position':np.zeros(len(t),np.int8),'pending':np.zeros(len(t),np.int8),'equity':np.ones(len(t))}
  return r,tr,{'status':'pass'}
 def label_reader(t,lo,hi):return np.ones(len(t),bool),np.ones(len(t),bool),np.ones(len(t),np.int8)
 replacements={'P':run,'A':a,'B':b,'load_stream':load_stream,'resolver':lambda:None,'year_grid':lambda lo,hi:None,'identity':lambda *args:'fixture','read_phase3a':fake_read,'labels_for_purged':label_reader,'_u_check':lambda f,s,r,tr:{'fold':f,'seed':s,'status':'pass','fixture_only':True}}
 with patch.multiple(ev,**replacements):receipt=ev.evaluate()
 if receipt['annual_accounts']!=90 or receipt['linked_accounts']!=30 or receipt['daily_rows']!=32880 or receipt['paired_rows']!=33:raise ValueError('synthetic evaluation incomplete')
 (root/'FIXTURE_ONLY.json').write_text(json.dumps({'status':'pass','fixture_only':True,'no_market_io':True,'account_reader':'fixture replay account adapter' if fitting_root is not None else 'mocked','run_root':str(run),'receipt':receipt},indent=2)+'\n')
 return run
