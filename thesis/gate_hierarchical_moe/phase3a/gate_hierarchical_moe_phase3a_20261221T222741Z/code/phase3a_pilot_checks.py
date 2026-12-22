"""Real-data checkpoint recovery and historical control checks for the pilot."""
import json
from pathlib import Path
import numpy as np
import torch
import bank
from clock import make_parts, supervised_mask
from fit_core import fit, sha
from training_data import apply_scaler

P = bank.P
B = bank.B

def _equal(a,b):
 if isinstance(a,torch.Tensor):
  assert isinstance(b,torch.Tensor) and torch.equal(a,b)
 elif isinstance(a,np.ndarray):
  assert isinstance(b,np.ndarray) and np.array_equal(a,b)
 elif isinstance(a,dict):
  assert set(a)==set(b)
  for k in a:_equal(a[k],b[k])
 elif isinstance(a,(tuple,list)):
  assert len(a)==len(b)
  for x,y in zip(a,b):_equal(x,y)
 else:assert a==b

def _head(path):
 m=json.loads((path/'HEAD.json').read_text()); f=path/m['file'];assert sha(f)==m['sha256']
 return torch.load(f,map_location='cpu',weights_only=False)

def check():
 """Use genuine A/B rows in isolated bounded three-epoch recovery fixtures."""
 design,dh=bank.design();root=P/'pilot'/'fit_recovery';receipt=root/'receipt.json'
 if receipt.exists():
  d=json.loads(receipt.read_text());assert d['status']=='pass' and d['design_sha256']==dh
  for path,h in d['checkpoint_hashes'].items():assert sha(P/path)==h
  return d
 features,labels=bank.arrays();parts,ar,av,sc=bank._scaler(1,features,labels)
 expert_train=(apply_scaler(ar['X'][:2048],sc),ar['target'][:2048]);expert_val=(apply_scaler(av['X'][:1024],sc),av['target'][:1024])
 source=P/'data/fold1_seed42_bank.npz';commit=json.loads((P/'data/fold1_seed42_bank_COMMIT.json').read_text());assert sha(source)==commit['sha256']
 with np.load(source,allow_pickle=False) as z:t=z['timestamp'];h=z['h'];logits=z['expert_logits']
 blocks=[];ts=labels['timestamp']
 for name,limit in [('B_fit',2048),('B_validation',1024)]:
  rows=np.flatnonzero(supervised_mask(ts,*parts[name]));obs=labels['label_observed'][rows];y=labels['outcome'][rows];rows=rows[obs&np.isin(y,[1,2])][:limit];pos=np.searchsorted(t,ts[rows]);assert np.all(pos<len(t)) and np.array_equal(t[pos],ts[rows]);blocks.append((h[pos],(labels['outcome'][rows]==1).astype(float),logits[pos]))
 records={};hashes={}
 for name,train,val in [('E1',expert_train,expert_val),('N',blocks[0],blocks[1])]:
  assert len(train[1])>512 and len(val[1])>0
  fingerprint=f'{dh}|isolated-real-recovery|{name}|{commit["sha256"]}'
  a=root/name/'uninterrupted';b=root/name/'resumed';kwargs=dict(fingerprint=fingerprint,max_epochs=3,patience=20,batch_size=512)
  n1,r1=fit(1,42,name,train,val,checkpoint_dir=a,**kwargs)
  if not (b/'HEAD.json').exists():
   try:fit(1,42,name,train,val,checkpoint_dir=b,interrupt_after=1,**kwargs)
   except InterruptedError:pass
   else:raise AssertionError('fit interruption was not exercised')
  n2,r2=fit(1,42,name,train,val,checkpoint_dir=b,**kwargs)
  _equal(r1,r2);_equal(n1.state_dict(),n2.state_dict());s1=_head(a);s2=_head(b)
  for k in ('model','optimizer','best_state','best_loss','best_epoch','stale','history','updates','sampler_rng'): _equal(s1[k],s2[k])
  for epoch in range(1,4):
   x=torch.load(a/f'epoch_{epoch:03d}.pt',map_location='cpu',weights_only=False);y=torch.load(b/f'epoch_{epoch:03d}.pt',map_location='cpu',weights_only=False)
   for k in ('model','optimizer','history','sampler_rng'): _equal(x[k],y[k])
  with torch.no_grad():_equal(n1(torch.from_numpy(np.ascontiguousarray(val[0]))),n2(torch.from_numpy(np.ascontiguousarray(val[0]))))
  for path in (a,b):
   hp=path/'HEAD.json';marker=json.loads(hp.read_text());cp=path/marker['file'];hashes[str(hp.relative_to(P))]=sha(hp);hashes[str(cp.relative_to(P))]=sha(cp)
  records[name]={'train_rows':len(train[1]),'validation_rows':len(val[1]),'epochs':3,'selected_epoch':r1['best_epoch'],'model_optimizer_history_sampler_predictions_equal':True}
 root.mkdir(parents=True,exist_ok=True);d={'status':'pass','design_sha256':dh,'models':records,'checkpoint_hashes':hashes};bank.atomic(receipt,d);return d

def check_u(record,hi):
 """Compare pilot U to authenticated Phase 2 economic path at the flat boundary."""
 import engine
 old=B/'runs/fold1_seed42/U';marker=engine.get(old/'COMMIT.json');account=engine.get(old/'COMPLETE.json');assert marker['account_sha256']==engine.sha(old/'COMPLETE.json') and marker['input_hash']==account['frozen_sha256'] and account['trace_sha256']==engine.sha(old/'decision_trace.npz') and account['complete'] and not account['pilot']
 r,tr=record[:2];prior=engine.load(old/'decision_trace.npz');n=np.searchsorted(prior['timestamp'],hi)
 for k in ('timestamp','B','direction','position','pending','equity','scheduled','flat_opportunity','order'):
  assert np.array_equal(tr[k],prior[k][:n]),'U prefix trace '+k
 trades=[t for t in account['trades'] if t['entry_slot']<hi//100]
 assert all(t['exit_slot']<hi//100 for t in trades) and engine.clean(r['trades'])==engine.clean(trades)
 assert engine.clean(r['events'])==engine.clean([e for e in account['events'] if e[0]<hi//100])
 olddays=account['daily_returns'][:len(r['daily_returns'])]
 for i,(a,b) in enumerate(zip(r['daily_returns'],olddays)):
  assert a['day']==b['day'] and a['return']==b['return'] and a['quote_start_valid']==b['quote_start_valid']
  if i+1<len(olddays):assert a['quote_end_valid']==b['quote_end_valid']
 assert len(olddays)==len(r['daily_returns']);assert abs(r['equity']-account['utc_boundary_equity'][str(hi//86400000)])<=2e-10
 return {'status':'pass','historical_account_sha256':marker['account_sha256'],'trades':len(trades),'days':len(olddays),'economics_and_trace_equal':True}
