"""Authenticated inference, C-only scoring calibration and bounded E streams."""
import hashlib,json,os,uuid
from pathlib import Path
import numpy as np,torch
from scipy.special import expit,logit
from phase3b_registry import ARMS,TASKS
from phase3b_training import P,P1,P2,P3A,frozen_design,start_states,System,digest
from training_data import apply_scaler
from clock import make_parts,supervised_mask
from phase1_models_ref import calibrate

def atomic(path,obj):
 path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_name(path.name+'.tmp');tmp.write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n');os.replace(tmp,path)
def quarantine(path):
 directory=P/'quarantine';directory.mkdir(exist_ok=True);os.replace(path,directory/(path.stem+'_'+uuid.uuid4().hex+path.suffix))
def save_npz(path,**values):
 path.parent.mkdir(parents=True,exist_ok=True);tmp=path.with_name(path.stem+'.tmp.npz');np.savez(tmp,**values);os.replace(tmp,path)
def predict(model,x,h,batch=32768):
 p=[];weights=[];banks=[];model.eval()
 with torch.no_grad():
  for i in range(0,len(x),batch):
   xx=torch.from_numpy(np.ascontiguousarray(x[i:i+batch]));hh=torch.from_numpy(np.ascontiguousarray(h[i:i+batch]));z,g=model(xx,hh)
   if model.arm=='Sj':p.append(torch.sigmoid(z).reshape(-1).numpy())
   else:
    q=torch.sigmoid(z);w=torch.softmax(g,dim=1);p.append(torch.sum(w*q,dim=1).numpy());weights.append(w.numpy());banks.append(q.numpy())
 return np.concatenate(p),None if not weights else np.concatenate(weights),None if not banks else np.concatenate(banks)

def selected(fold,seed,arm,states):
 root=P/f'fits/fold{fold}_seed{seed}/{arm}';meta=json.loads((root/'COMMIT.json').read_text());q=root/'selected.npz'
 if meta['fold']!=fold or meta['seed']!=seed or meta['arm']!=arm or digest(q)!=meta['selected_sha256']:raise ValueError('selected fit receipt mismatch')
 _,dh=frozen_design();payload=meta['inputs'];fingerprint=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest()
 if payload['design']!=dh or payload['fold']!=fold or payload['seed']!=seed or payload['arm']!=arm or fingerprint!=meta['fingerprint']:raise ValueError('selected fit design or fingerprint mismatch')
 model=System(fold,seed,arm,states)
 with np.load(q,allow_pickle=False) as z:model.load_state_dict({k:torch.from_numpy(z[k].copy()) for k in z.files},strict=True)
 model.eval();return model,meta

def compile_cell(fold,seed):
 _,dh=frozen_design();states,starts=start_states(fold,seed);cfg=json.loads((P3A/'CONFIG_FROZEN.json').read_text());source=P3A/f'data/fold{fold}_seed{seed}_bank.npz';rel=source.relative_to(P3A).as_posix()
 if digest(source)!=cfg['artifact_sha256'][rel]:raise ValueError('starting bank checksum mismatch')
 forecast=P2/f'data/fold{fold}_forecasts.npz';receipt=json.loads((P2/'review/forecast_preparation.json').read_text())['records'][fold-1]
 if digest(forecast)!=receipt['forecast_sha256']:raise ValueError('historical forecast checksum mismatch')
 features=P2/'data/development_features.npz'
 if digest(features)!='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff':raise ValueError('feature checksum mismatch')
 with np.load(source,allow_pickle=False) as z:t=z['timestamp'];h=z['h'];P0=z['P'];ps=z['p_S'];pu=z['p_U']
 with np.load(forecast,allow_pickle=False) as z:
  if not np.array_equal(t,z['timestamp']) or not np.array_equal(h,z['h']) or not np.array_equal(pu,z['pU']):raise ValueError('historical forecast join mismatch')
 with np.load(features,allow_pickle=False) as z:
  ft=z['timestamp'];ix=np.searchsorted(ft,t)
  if np.any(ix>=len(ft)) or not np.array_equal(ft[ix],t):raise ValueError('feature timestamp join mismatch')
  x=np.column_stack((z['T'][ix],z['Z'][ix],z['J'][ix],z['R'][ix],h))
 scaler=P3A/f'models/fold{fold}_scaler.json';sr=scaler.relative_to(P3A).as_posix()
 if digest(scaler)!=cfg['artifact_sha256'][sr]:raise ValueError('scaler mismatch')
 sc=json.loads(scaler.read_text());x=apply_scaler(x,sc)
 # Independently reproduce the complete authenticated starting bank in P3A batch layout.
 columns=[]
 with torch.no_grad():
  for name in ('E1','E2','E3','E4','S'):
   from mixture import expert
   net=expert(fold,seed,name);net.load_state_dict(states[name]);net.eval();v=[]
   for i in range(0,len(x),32768):v.append(torch.sigmoid(net(torch.from_numpy(np.ascontiguousarray(x[i:i+32768])))).numpy().reshape(-1))
   columns.append(np.concatenate(v))
 if not np.allclose(np.column_stack(columns[:4]),P0,rtol=0,atol=1e-12) or not np.allclose(columns[4],ps,rtol=0,atol=1e-12):raise ValueError('inherited predictions not reproduced')
 output={'timestamp':t,'h':h,'P0':P0,'p_Ff':np.sum(P0*.25,axis=1),'p_Sf':ps,'p_U':pu};output['group']=(P0>.5).sum(axis=1).astype(np.int8);output['ties']=(P0==.5).sum(axis=1).astype(np.int8);hashes={}
 for arm in TASKS:
  model,meta=selected(fold,seed,arm,states);p,w,bank=predict(model,x,h)
  if meta['best_epoch']==0:
   ref=ps if arm=='Sj' else output['p_Ff']
   if not np.allclose(p,ref,rtol=0,atol=1e-12):raise ValueError('epoch-zero output mismatch '+arm)
   p=ref.copy()
  if not np.isfinite(p).all() or ((p<0)|(p>1)).any():raise ValueError('invalid predicted probability')
  output['p_'+arm]=p
  if w is not None:output['weight_'+arm]=w
  if arm in ('Fj','Aj','Nj'):output['P_'+arm]=bank
  hashes[arm]=meta['selected_sha256']
 target=P/f'data/fold{fold}_seed{seed}_inference.npz';marker=target.with_name(target.stem+'_COMMIT.json');fingerprint=hashlib.sha256(json.dumps({'design':dh,'starts':starts,'models':hashes,'source':cfg['artifact_sha256'][rel],'forecast':receipt['forecast_sha256']},sort_keys=True).encode()).hexdigest()
 if marker.exists():
  meta=json.loads(marker.read_text())
  if meta['fingerprint']!=fingerprint or digest(target)!=meta['sha256']:raise ValueError('inference commit mismatch')
  return meta
 if target.exists():quarantine(target)
 save_npz(target,**output)
 with np.load(target,allow_pickle=False) as z:
  for k,v in output.items():
   if not np.array_equal(z[k],v):raise ValueError('inference reload mismatch: '+k)
 meta={'fold':fold,'seed':seed,'fingerprint':fingerprint,'rows':len(t),'sha256':digest(target),'inherited_start_reproduced':True,'E_labels_accessed':False};atomic(marker,meta);return meta

def calibrate_C(fold,seed):
 _,dh=frozen_design();source=P/f'data/fold{fold}_seed{seed}_inference.npz';marker=json.loads(source.with_name(source.stem+'_COMMIT.json').read_text())
 if digest(source)!=marker['sha256']:raise ValueError('inference checksum')
 label=P2/'data/training_labels.npz'
 if digest(label)!='4da678aa0bc328e841332ca6979ed0a106ef953bb51441e137d66c6e0f65fcd9':raise ValueError('label cache checksum')
 parts=make_parts(json.loads((P1/'split_manifest.json').read_text())['folds'][fold-1])
 with np.load(label,allow_pickle=False) as z:t=z['timestamp'];obs=z['label_observed'];y=z['outcome']
 rows=np.flatnonzero(supervised_mask(t,*parts['C']));v=y[rows];rows=rows[obs[rows]&np.isin(v,[1,2])];target=(y[rows]==1).astype(float)
 if len(target)!=[4893,2321,7237][fold-1] or len(np.unique(target))!=2:raise ValueError('C support mismatch')
 with np.load(source,allow_pickle=False) as z:
  ts=z['timestamp'];ix=np.searchsorted(ts,t[rows])
  if np.any(ix>=len(ts)) or not np.array_equal(ts[ix],t[rows]):raise ValueError('C timestamp join mismatch')
  out=[]
  for arm in ARMS:
   fingerprint=hashlib.sha256(f'{dh}|{marker["sha256"]}|{fold}|{seed}|{arm}|C'.encode()).hexdigest();path=P/f'calibration/fold{fold}_seed{seed}_{arm}.json'
   if path.exists():
    d=json.loads(path.read_text())
    if d['fingerprint']!=fingerprint:raise ValueError('calibration identity mismatch')
   else:
    p=z['p_'+arm][ix];cal=calibrate(p,target,intercept=False,penalty=1e-4);s=float(cal['slope'])
    if not np.isfinite(s) or s<=0 or cal['intercept']!=0:raise ValueError('invalid calibration')
    d={'fold':fold,'seed':seed,'arm':arm,'fingerprint':fingerprint,'C_hits':len(target),'calibration':cal,'effective_raw_upper':float(expit(logit(.55)/s)),'effective_raw_lower':float(expit(logit(.45)/s)),'scoring_only':True};atomic(path,d)
   if arm=='U':
    ref=json.loads((P2/f'calibration/fold{fold}_seed{seed}_U.json').read_text())
    if d['calibration']!=ref['calibration']:raise ValueError('U calibration mismatch')
   out.append(d)
 return out

def compile_E(fold,seed):
 _,dh=frozen_design();src=P/f'data/fold{fold}_seed{seed}_inference.npz';sm=json.loads(src.with_name(src.stem+'_COMMIT.json').read_text())
 if digest(src)!=sm['sha256']:raise ValueError('inference checksum')
 ref=P2/f'data/fold{fold}_seed{seed}_streams.npz';entries=json.loads((P2/'review/E_stream_verification.json').read_text())['records'];q=[r for r in entries if (r['fold'],r['seed'])==(fold,seed)]
 if len(q)!=1 or digest(ref)!=q[0]['stream_sha256']:raise ValueError('inherited stream mismatch')
 previous=P3A/f'data/fold{fold}_seed{seed}_E.npz';cfg=json.loads((P3A/'CONFIG_FROZEN.json').read_text());previous_rel=previous.relative_to(P3A).as_posix()
 if digest(previous)!=cfg['artifact_sha256'][previous_rel]:raise ValueError('Phase 3A E stream mismatch')
 with np.load(src,allow_pickle=False) as z,np.load(ref,allow_pickle=False) as old,np.load(previous,allow_pickle=False) as prior:
  t=z['timestamp'];et=old['timestamp'];ix=np.searchsorted(t,et)
  if np.any(ix>=len(t)) or not np.array_equal(t[ix],et) or not np.array_equal(prior['timestamp'],et):raise ValueError('E clock mismatch')
  data={k:(z[k][ix] if z[k].shape and z[k].shape[0]==len(t) else z[k]) for k in z.files};data['timestamp']=et;data['B']=old['B']
  for new,oldname in (('p_Ff','p_F'),('p_Sf','p_S'),('p_U','p_U')):
   if not np.array_equal(data[new],prior[oldname]):raise ValueError('fixed-control mismatch: '+new)
  if not np.array_equal(data['p_U'],old['p_U']) or not np.array_equal(data['B'],prior['B']) or not np.array_equal(data['group'],prior['group']):raise ValueError('inherited breakout/U/group mismatch')
  if len(et)!=[516535,506530,522725][fold-1]:raise ValueError('E origin count mismatch')
 target=P/f'data/fold{fold}_seed{seed}_E.npz';marker=target.with_name(target.stem+'_COMMIT.json');fp=hashlib.sha256(f'{dh}|{sm["sha256"]}|{q[0]["stream_sha256"]}|E'.encode()).hexdigest()
 if marker.exists():
  meta=json.loads(marker.read_text())
  if meta['fingerprint']!=fp or digest(target)!=meta['sha256']:raise ValueError('E commit mismatch')
  return meta
 if target.exists():quarantine(target)
 save_npz(target,**data);meta={'fold':fold,'seed':seed,'fingerprint':fp,'sha256':digest(target),'rows':len(et),'fixed_control_streams_exact':True,'E_labels_accessed':False};atomic(marker,meta);return meta
