"""Fit the fixed Phase 2 B-only gate matrix, with atomic per-fit checkpoints.

This component does not simulate trades or inspect E outcomes or performance.
"""
import hashlib,json,os,time,datetime
from pathlib import Path
import numpy as np
import torch
from clock import make_parts,supervised_mask
from comparators import fit_constant
from gates import fit_gate
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def atomic(p,x):
 p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n');os.replace(tmp,p)
def status(phase,**kw):
 d={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'phase':phase,**kw};atomic(P/'status.json',d)
 with (P/'events.jsonl').open('a') as f:f.write(json.dumps(d)+'\n')
 print(json.dumps(d),flush=True)
def main():
 p=P/'review/forecast_preparation.json';fmeta=json.loads(p.read_text());assert fmeta['status']=='pass' and fmeta['labels_accessed'] is False;forecastconfig=P/'FORECAST_CONFIG.json';assert sha(forecastconfig)==fmeta['config_sha256'];forecastspec=json.loads(forecastconfig.read_text());assert sha(P/'code/prepare_forecasts.py')==forecastspec['code_sha256']
 lpath=P/'data/training_labels.npz';lm=json.loads((P/'review/training_labels_preparation.json').read_text());assert lm['status']=='pass' and sha(lpath)==lm['sha256'];split=json.loads((A/'split_manifest.json').read_text());assert sha(A/'split_manifest.json')=='cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f'
 for rec in fmeta['records']:assert sha(P/f'data/fold{rec["fold"]}_forecasts.npz')==rec['forecast_sha256'] and sha(P/f'heads/fold{rec["fold"]}.json')==rec['head_sha256']
 spec={'scope':'B-only gate fitting; not the complete Phase 2 frozen configuration','forecast_config_sha256':sha(forecastconfig),'forecast_files':{str(x['fold']):x['forecast_sha256'] for x in fmeta['records']},'labels_sha256':sha(lpath),'split_sha256':sha(A/'split_manifest.json'),'code_sha256':{name:sha(P/'code'/name) for name in ('fit_gates.py','gates.py','comparators.py','clock.py')},'architectures':{'A':'Linear(5,1) sigmoid','N':'Linear(5,8), tanh, Linear(8,1), sigmoid','A0':'independent affine neutral control','N0':'independent neural neutral control'},'optimizer':{'name':'Adam','learning_rate':.001,'batch_size':512,'max_epochs':300,'patience':20,'min_validation_improvement':1e-7},'seeds':[42,43,44],'gate_fit_keys':36,'K_fit_keys':3,'target':'B-fit observed hit direction only','numpy':np.__version__,'torch':torch.__version__};conf=P/'GATE_FIT_CONFIG.json'
 if conf.exists():assert json.loads(conf.read_text())==spec,'incompatible gate-fit resume'
 else:atomic(conf,spec)
 frozen=sha(conf)
 with np.load(lpath,allow_pickle=False) as z:ts=z['timestamp'];observed=z['label_observed'];outcome=z['outcome']
 completed=0;durations=[];started=time.monotonic()
 for fold in (1,2,3):
  path=P/f'data/fold{fold}_forecasts.npz'
  with np.load(path,allow_pickle=False) as z:t=z['timestamp'];pt=z['pT'];pm=z['pM'];h=z['h']
  part=make_parts(split['folds'][fold-1]);data=[]
  for pname in ('B_fit','B_validation'):
   # Apply fold-specific time and horizon purge before accessing outcome values.
   rows=np.flatnonzero(supervised_mask(ts,*part[pname]));obs=observed[rows];yy=outcome[rows];hits=obs&((yy==1)|(yy==2));chosen=rows[hits];pos=np.searchsorted(t,ts[chosen]);assert np.all(pos<len(t)) and np.array_equal(t[pos],ts[chosen]);y=(outcome[chosen]==1).astype(float);assert len(y)>0 and len(np.unique(y))==2;data.append((h[pos],pt[pos],pm[pos],y))
  train,val=data;kpath=P/f'gates/fold{fold}_K.json'
  if kpath.exists():k=json.loads(kpath.read_text());assert k['fingerprint']==frozen and k['fold']==fold
  else:
   k=fit_constant(train[1],train[2],train[3]);k.update(fold=fold,fingerprint=frozen,fit_hits=len(train[3]),validation_hits=len(val[3]));atomic(kpath,k)
  for seed in (42,43,44):
   for arm,kind,neutral in (('A','affine',False),('A0','affine',True),('N','neural',False),('N0','neural',True)):
    dest=P/f'gates/fold{fold}_seed{seed}_{arm}.json';ckpt=P/f'checkpoints/fold{fold}_seed{seed}_{arm}.pt';key=f'{frozen}:fold{fold}:seed{seed}:arm{arm}';tic=time.monotonic()
    if dest.exists():
     saved=json.loads(dest.read_text());assert saved['fingerprint']==key and saved['fold']==fold and saved['seed']==seed and saved['arm']==arm and ckpt.exists();cached=True
    else:
     cached=False;tr=(train[0],train[1],np.full(len(train[2]),.5) if neutral else train[2],train[3]);va=(val[0],val[1],np.full(len(val[2]),.5) if neutral else val[2],val[3]);status('gate_fitting',fold=fold,seed=seed,arm=arm,epoch=0,completed=completed,expected=36)
     def on_epoch(epoch,row):
      if epoch%10==0:status('gate_fitting',fold=fold,seed=seed,arm=arm,epoch=epoch,completed=completed,expected=36,elapsed_seconds=round(time.monotonic()-started,1),eta_seconds=(sum(durations)/len(durations)*(36-completed) if durations else None))
     model,fit=fit_gate(tr,va,kind,seed,checkpoint=ckpt,fingerprint=key,on_epoch=on_epoch);weights={k:v.detach().numpy().tolist() for k,v in model.state_dict().items()};saved={'fold':fold,'seed':seed,'arm':arm,'fingerprint':key,'fit_hits':len(tr[3]),'validation_hits':len(va[3]),'checkpoint_sha256':sha(ckpt),'weights':weights,**fit};atomic(dest,saved)
    completed+=1;elapsed=time.monotonic()-tic
    if not cached:durations.append(elapsed)
    status('gate_fit_verified',fold=fold,seed=seed,arm=arm,completed=completed,expected=36,best_epoch=saved['best_epoch'],final_epoch=saved['final_epoch'],elapsed_seconds=round(elapsed,2),eta_seconds=(sum(durations)/len(durations)*(36-completed) if durations else None),reused=cached)
 assert completed==36;atomic(P/'review/gate_fitting.json',{'status':'pass','gate_fit_keys':completed,'K_fit_keys':3,'gate_config_sha256':frozen,'not_E_performance':True});status('gate_fitting_complete',completed=completed,expected=36,elapsed_seconds=time.monotonic()-started)
if __name__=='__main__':
 try:main()
 except Exception as e:status('gate_fitting_blocked',error=type(e).__name__,detail=str(e));raise
