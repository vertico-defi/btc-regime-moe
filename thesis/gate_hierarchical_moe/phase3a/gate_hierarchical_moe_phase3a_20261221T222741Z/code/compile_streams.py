"""Compile frozen-bank allocation streams and scoring-only C calibration."""
import hashlib,json,os,uuid
from pathlib import Path
import numpy as np
from scipy.special import expit,logit
from bank import P,A,B,design,sha,atomic
from allocators import _selected
from routing import streams,weights,ARMS
from clock import make_parts,supervised_mask
from phase1_models_ref import calibrate

def _quarantine(path):
 if path.exists():
  q=P/'quarantine';q.mkdir(parents=True,exist_ok=True);os.replace(path,q/(path.name+'_'+uuid.uuid4().hex))

def compile_streams(fold,seed):
 _,dh=design();bank=P/f'data/fold{fold}_seed{seed}_bank.npz';bm=json.loads((P/f'data/fold{fold}_seed{seed}_bank_COMMIT.json').read_text());assert sha(bank)==bm['sha256'];bh=bm['sha256'];root=P/f'allocators/fold{fold}_seed{seed}';kpath=root/'K.json';km=json.loads(kpath.read_text());fingerprint=hashlib.sha256(f'{dh}|{bh}|{fold}|{seed}'.encode()).hexdigest();assert km['fingerprint']==fingerprint;models={};hashes={}
 for name in ('A','N'):
  path=root/name;d=json.loads((path/'COMMIT.json').read_text());assert d['fingerprint']==hashlib.sha256(f'{fingerprint}|{name}'.encode()).hexdigest() and d['bank_sha256']==bh;models[name]=_selected(path/'selected.npz',d,fold,seed,name);hashes[name]=d['selected_sha256']
 spec={'design':dh,'bank':bh,'K':sha(kpath),'allocators':hashes};streamfp=hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest();target=P/f'data/fold{fold}_seed{seed}_routed.npz';marker=P/f'data/fold{fold}_seed{seed}_routed_COMMIT.json'
 if marker.exists():
  m=json.loads(marker.read_text());assert m['fingerprint']==streamfp and sha(target)==m['sha256']
 else:
  _quarantine(target)
  with np.load(bank,allow_pickle=False) as z:t=z['timestamp'];h=z['h'];bankp=z['P'];single=z['p_S'];u=z['p_U']
  wa=weights(models['A'],h);wn=weights(models['N'],h);wk=np.asarray(km['weights'],dtype=float);p,groups,ties=streams(bankp,single,u,wa,wn,wk);assert np.all(np.diff(t)>0);target.parent.mkdir(parents=True,exist_ok=True);tmp=target.with_name(target.stem+'.tmp.npz');_quarantine(tmp);np.savez(tmp,timestamp=t,h=h,P=bankp,weight_A=wa,weight_N=wn,weight_K=wk,group=groups,ties=ties,**{f'p_{k}':v for k,v in p.items()});os.replace(tmp,target)
  with np.load(target,allow_pickle=False) as z:
   assert np.array_equal(z['timestamp'],t) and np.array_equal(z['P'],bankp)
   for name in ARMS:assert np.array_equal(z[f'p_{name}'],p[name])
  m={'fold':fold,'seed':seed,'fingerprint':streamfp,'sha256':sha(target),'rows':len(t),'E_labels_accessed':False};atomic(marker,m)
 return m

def calibrate_C(fold,seed):
 _,dh=design();target=P/f'data/fold{fold}_seed{seed}_routed.npz';marker=json.loads((P/f'data/fold{fold}_seed{seed}_routed_COMMIT.json').read_text());assert sha(target)==marker['sha256'];labels=B/'data/training_labels.npz';assert sha(labels)=='4da678aa0bc328e841332ca6979ed0a106ef953bb51441e137d66c6e0f65fcd9';split=json.loads((A/'split_manifest.json').read_text());parts=make_parts(split['folds'][fold-1]);
 with np.load(labels,allow_pickle=False) as z:ts=z['timestamp'];obs=z['label_observed'];y=z['outcome']
 rows=np.flatnonzero(supervised_mask(ts,*parts['C']));v=y[rows];rows=rows[obs[rows]&np.isin(v,[1,2])];target_y=(y[rows]==1).astype(float);assert len(target_y)==[4893,2321,7237][fold-1] and len(np.unique(target_y))==2
 with np.load(target,allow_pickle=False) as z:
  t=z['timestamp'];pos=np.searchsorted(t,ts[rows]);assert np.all(pos<len(t)) and np.array_equal(t[pos],ts[rows]);records=[]
  for arm in ARMS:
   fp=hashlib.sha256(f'{dh}|{marker["sha256"]}|{fold}|{seed}|{arm}|C'.encode()).hexdigest();dest=P/f'calibration/fold{fold}_seed{seed}_{arm}.json'
   if dest.exists():d=json.loads(dest.read_text());assert d['fingerprint']==fp
   else:
    p=z[f'p_{arm}'][pos];cal=calibrate(p,target_y,intercept=False,penalty=1e-4);s=float(cal['slope']);assert np.isfinite(s) and s>0 and cal['intercept']==0.;x=logit(np.clip(p,1e-12,1-1e-12));upper=logit(.55);lower=logit(.45);assert np.array_equal(x>=upper,s*x>=s*upper) and np.array_equal(x<=lower,s*x<=s*lower);d={'fold':fold,'seed':seed,'arm':arm,'fingerprint':fp,'C_hits':len(target_y),'calibration':cal,'effective_raw_upper':float(expit(upper/s)),'effective_raw_lower':float(expit(lower/s)),'scoring_only':True};atomic(dest,d)
   if arm=='U':
    p2=json.loads((B/f'calibration/fold{fold}_seed{seed}_U.json').read_text());assert d['calibration']==p2['calibration']
   records.append(d)
 assert len(records)==10;print('C_CALIBRATION_VERIFIED',fold,seed,len(records),flush=True);return records

def compile_E(fold,seed):
 _,dh=design();routed=P/f'data/fold{fold}_seed{seed}_routed.npz';rm=json.loads((P/f'data/fold{fold}_seed{seed}_routed_COMMIT.json').read_text());assert sha(routed)==rm['sha256'];p2=B/f'data/fold{fold}_seed{seed}_streams.npz';receipts=json.loads((B/'review/E_stream_verification.json').read_text())['records'];q=[x for x in receipts if (x['fold'],x['seed'])==(fold,seed)];assert len(q)==1 and sha(p2)==q[0]['stream_sha256'];fingerprint=hashlib.sha256(f'{dh}|{rm["sha256"]}|{q[0]["stream_sha256"]}|E'.encode()).hexdigest();target=P/f'data/fold{fold}_seed{seed}_E.npz';marker=P/f'data/fold{fold}_seed{seed}_E_COMMIT.json'
 if marker.exists():
  m=json.loads(marker.read_text());assert m['fingerprint']==fingerprint and sha(target)==m['sha256'];return m
 _quarantine(target)
 with np.load(routed,allow_pickle=False) as z,np.load(p2,allow_pickle=False) as old:
  t=z['timestamp'];et=old['timestamp'];ix=np.searchsorted(t,et);assert np.all(ix<len(t)) and np.array_equal(t[ix],et) and np.array_equal(z['p_U'][ix],old['p_U']);data={'timestamp':et,'B':old['B'],'P':z['P'][ix],'h':z['h'][ix],'weight_A':z['weight_A'][ix],'weight_N':z['weight_N'][ix],'weight_K':z['weight_K'],'group':z['group'][ix],'ties':z['ties'][ix]};data.update({f'p_{a}':z[f'p_{a}'][ix] for a in ARMS})
  assert len(et)==[516535,506530,522725][fold-1] and np.array_equal(data['group'],np.sum(data['P']>.5,axis=1))
  tmp=target.with_name(target.stem+'.tmp.npz');_quarantine(tmp);np.savez(tmp,**data);os.replace(tmp,target)
 with np.load(target,allow_pickle=False) as z:
  assert set(z.files)==set(data)
  for name in data:assert np.array_equal(z[name],data[name]),name
 m={'fold':fold,'seed':seed,'fingerprint':fingerprint,'sha256':sha(target),'rows':len(data['timestamp']),'U_exact_reuse':True,'breakout_exact_reuse':True,'E_labels_accessed':False};atomic(marker,m);print('E_STREAM_VERIFIED',fold,seed,m['rows'],flush=True);return m
