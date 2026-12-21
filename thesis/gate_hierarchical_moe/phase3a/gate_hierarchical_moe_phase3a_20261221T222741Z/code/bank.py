"""Frozen-design Phase 3A bank fitting and forecast-cache primitives.

All access is read-only to Phase 2. This module has no launch side effect.
"""
import hashlib,json,os,uuid
from pathlib import Path
import numpy as np,torch
from clock import make_parts
from training_data import training_rows,fit_scaler,apply_scaler
from mixture import expert
from fit_core import fit
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';B=ROOT/'experiments/gate_hierarchical_moe_phase2_20261221T095433Z'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
def atomic(p,x):
 p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n');os.replace(tmp,p)
def design():
 p=P/'DESIGN_FROZEN.json'
 if not p.is_file():raise RuntimeError('complete Phase 3A design must be frozen before fitting')
 d=json.loads(p.read_text())
 if d.get('status')!='frozen_complete':raise ValueError('incomplete design freeze')
 for name,h in d['code_sha256'].items():
  if sha(P/'code'/name)!=h:raise ValueError('frozen implementation changed: '+name)
 return d,sha(p)
def arrays():
 pre=json.loads((P/'review/preflight.json').read_text());assert pre['status']=='pass'
 feature=B/'data/development_features.npz';label=B/'data/training_labels.npz';assert sha(feature)=='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff' and sha(label)=='4da678aa0bc328e841332ca6979ed0a106ef953bb51441e137d66c6e0f65fcd9'
 with np.load(feature,allow_pickle=False) as z:f={k:z[k] for k in ('timestamp','log_v','T','Z','J','R','I','D')}
 with np.load(label,allow_pickle=False) as z:l={k:z[k] for k in ('timestamp','label_observed','outcome')}
 return f,l

def _scaler(fold,features,labels):
 splitpath=A/'split_manifest.json';assert sha(splitpath)=='cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f';split=json.loads(splitpath.read_text());parts=make_parts(split['folds'][fold-1]);p2cfg=B/'CONFIG_FROZEN.json';assert sha(p2cfg)=='dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5';cfg=json.loads(p2cfg.read_text());headcfg=B/'HEAD_FIT_CONFIG.json';forecastcfg=B/'FORECAST_CONFIG.json';assert sha(headcfg)==cfg['artifact_sha256']['HEAD_FIT_CONFIG.json'] and sha(forecastcfg)==cfg['artifact_sha256']['FORECAST_CONFIG.json'];tf=A/f'runs/phase1/fold{fold}_seed42/transforms.json';assert sha(tf)==json.loads(headcfg.read_text())['dependencies']['transform_hashes'][f'fold{fold}_seed42'];transform=json.loads(tf.read_text());fitrows=training_rows(features,labels,*parts['A_fit'],transform['mean'],transform['std']);valrows=training_rows(features,labels,*parts['A_validation'],transform['mean'],transform['std']);expected=json.loads((P/'review/preflight.json').read_text())['training_part_counts'][fold-1]['hit_counts'];assert [len(fitrows['target']),len(valrows['target'])]==expected[:2];sc=fit_scaler(fitrows['X']);hp=B/f'heads/fold{fold}.json';assert sha(hp)==json.loads(forecastcfg.read_text())['heads_sha256'][str(fold)];head=json.loads(hp.read_text())['direct'];assert np.allclose(sc['mean'],head['mean'],rtol=0,atol=1e-12) and np.allclose(sc['scale'],head['scale'],rtol=0,atol=1e-12) and np.array_equal(sc['constant'],head['constant']);return parts,fitrows,valrows,sc

def _quarantine(path):
 if path.exists():
  q=P/'quarantine';q.mkdir(parents=True,exist_ok=True);os.replace(path,q/(path.name+'_'+uuid.uuid4().hex))

def _load_selected(path,meta,fold,seed,name):
 if not path.is_file() or sha(path)!=meta['selected_sha256']:raise ValueError('selected checkpoint checksum')
 model=expert(fold,seed,name)
 with np.load(path,allow_pickle=False) as z:state={k:torch.from_numpy(z[k].copy()) for k in z.files}
 model.load_state_dict(state,strict=True);model.eval();return model

def fit_bank(fold,seed):
 d,dh=design()
 if fold not in (1,2,3) or seed not in (42,43,44):raise ValueError('invalid bank key')
 features,labels=arrays();parts,fitrows,valrows,sc=_scaler(fold,features,labels);scaler={'fold':fold,'mean':sc['mean'].tolist(),'scale':sc['scale'].tolist(),'constant':sc['constant'].tolist(),'A_fit_hits':len(fitrows['target']),'A_validation_hits':len(valrows['target']),'design_sha256':dh};sp=P/f'models/fold{fold}_scaler.json'
 if sp.exists():assert json.loads(sp.read_text())==scaler
 else:atomic(sp,scaler)
 train=(apply_scaler(fitrows['X'],sc),fitrows['target']);valid=(apply_scaler(valrows['X'],sc),valrows['target']);records=[];nets={}
 for name in ('E1','E2','E3','E4','S'):
  path=P/f'models/fold{fold}_seed{seed}/{name}';selected=path/'selected.npz';marker=path/'COMMIT.json';key=hashlib.sha256(f'{dh}|{sha(sp)}|{fold}|{seed}|{name}'.encode()).hexdigest()
  if marker.exists():
   meta=json.loads(marker.read_text());assert meta['fingerprint']==key;net=_load_selected(selected,meta,fold,seed,name)
  else:
   _quarantine(selected)
   net,details=fit(fold,seed,name,train,valid,fingerprint=key,checkpoint_dir=path/'checkpoints');tmp=path/'selected.tmp.npz';np.savez(tmp,**{k:v.detach().numpy() for k,v in net.state_dict().items()});os.replace(tmp,selected);meta={'fold':fold,'seed':seed,'model':name,'fingerprint':key,'selected_sha256':sha(selected),'best_epoch':details['best_epoch'],'final_epoch':details['final_epoch'],'cap_hit':details['cap_hit'],'fit_hits':len(train[1]),'validation_hits':len(valid[1]),'history':details['history']};atomic(marker,meta);check=_load_selected(selected,meta,fold,seed,name)
   for a,b in zip(net.parameters(),check.parameters()):assert torch.equal(a,b)
  nets[name]=net;records.append(meta);print('BANK_MODEL_VERIFIED',fold,seed,name,meta['best_epoch'],flush=True)
 return {'scaler':scaler,'models':records}

def _predict(model,x,batch=32768):
 values=[];model.eval()
 with torch.no_grad():
  for i in range(0,len(x),batch):values.append(model(torch.from_numpy(np.ascontiguousarray(x[i:i+batch]))).numpy().reshape(-1))
 return np.concatenate(values) if values else np.empty(0,dtype=np.float64)

def build_forecasts(fold,seed):
 d,dh=design();sp=P/f'models/fold{fold}_scaler.json';sc0=json.loads(sp.read_text());assert sc0['design_sha256']==dh;sc={'mean':np.asarray(sc0['mean']),'scale':np.asarray(sc0['scale']),'constant':np.asarray(sc0['constant'],dtype=bool)};nets={};model_hashes={}
 for name in ('E1','E2','E3','E4','S'):
  path=P/f'models/fold{fold}_seed{seed}/{name}';meta=json.loads((path/'COMMIT.json').read_text());expected=hashlib.sha256(f'{dh}|{sha(sp)}|{fold}|{seed}|{name}'.encode()).hexdigest();assert meta['fingerprint']==expected;nets[name]=_load_selected(path/'selected.npz',meta,fold,seed,name);model_hashes[name]=meta['selected_sha256']
 source=B/f'data/fold{fold}_forecasts.npz';old=json.loads((B/'review/forecast_preparation.json').read_text())['records'][fold-1];assert sha(source)==old['forecast_sha256'];fingerprint=hashlib.sha256(json.dumps({'design':dh,'models':model_hashes,'scaler':sha(sp),'source':old['forecast_sha256']},sort_keys=True).encode()).hexdigest();target=P/f'data/fold{fold}_seed{seed}_bank.npz';marker=P/f'data/fold{fold}_seed{seed}_bank_COMMIT.json'
 if marker.exists():
  meta=json.loads(marker.read_text());assert meta['fingerprint']==fingerprint and sha(target)==meta['sha256'];return meta
 _quarantine(target)
 with np.load(source,allow_pickle=False) as z:t=z['timestamp'];h=z['h'];pu=z['pU']
 feature=B/'data/development_features.npz';assert sha(feature)=='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff'
 with np.load(feature,allow_pickle=False) as f:
  ft=f['timestamp'];idx=np.searchsorted(ft,t);assert np.all(idx<len(ft)) and np.array_equal(ft[idx],t);x=np.column_stack((f['T'][idx],f['Z'][idx],f['J'][idx],f['R'][idx],h))
 x=apply_scaler(x,sc);logits=np.column_stack([_predict(nets[name],x) for name in ('E1','E2','E3','E4')]);single=_predict(nets['S'],x);probs=torch.sigmoid(torch.from_numpy(logits)).numpy();ps=torch.sigmoid(torch.from_numpy(single)).numpy();assert logits.shape==(len(t),4) and h.shape==(len(t),5) and np.isfinite(logits).all() and np.isfinite(ps).all();assert ((0<=probs)&(probs<=1)).all()
 # Reloaded selected weights must reproduce the identical full prediction arrays.
 for j,name in enumerate(('E1','E2','E3','E4')):assert np.array_equal(_predict(nets[name],x),logits[:,j])
 assert np.array_equal(_predict(nets['S'],x),single)
 split=json.loads((A/'split_manifest.json').read_text());a,b=split['folds'][fold-1]['E'];lo=int(__import__('pandas').Timestamp(a).timestamp()*1000);hi=int(__import__('pandas').Timestamp(b).timestamp()*1000);e=(t>=lo)&(t<hi);oldstream=B/f'data/fold{fold}_seed{seed}_streams.npz';receipt=json.loads((B/'review/E_stream_verification.json').read_text());r=[q for q in receipt['records'] if (q['fold'],q['seed'])==(fold,seed)];assert len(r)==1 and sha(oldstream)==r[0]['stream_sha256']
 with np.load(oldstream,allow_pickle=False) as z:assert np.array_equal(t[e],z['timestamp']) and np.array_equal(pu[e],z['p_U'])
 target.parent.mkdir(parents=True,exist_ok=True);tmp=target.with_name(target.stem+'.tmp.npz');np.savez(tmp,timestamp=t,h=h,expert_logits=logits,P=probs,p_S=ps,p_U=pu);os.replace(tmp,target);meta={'fold':fold,'seed':seed,'fingerprint':fingerprint,'rows':len(t),'sha256':sha(target),'selected_models':model_hashes,'no_E_labels_accessed':True};atomic(marker,meta);print('BANK_FORECAST_VERIFIED',fold,seed,len(t),flush=True);return meta
