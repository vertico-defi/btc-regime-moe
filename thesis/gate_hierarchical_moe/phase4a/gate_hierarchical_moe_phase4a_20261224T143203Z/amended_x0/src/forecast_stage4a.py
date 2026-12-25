"""Frozen model C-calibration and unlabeled E forecast materialization."""
import gc,hashlib,json,os,uuid
from pathlib import Path
import numpy as np
from inputs4a import ROOT,EX
from feature_stage4a import sha,atomic
from training4a import design,fold_inputs,logits,bank_commits
from model_inputs4a import inputs
from forecasts4a import directional,routed,calibrations


def marker_hashes(fold,seed):
 out={}
 for cond,models in [('X0',('E1','E2','E3','E4','A','N')),('X1',('E1','E2','E3','E4','A','N')),('X2',('A','N')),('X3',('E1','E2','E3','E4','A','N'))]:
  for model in models:
   root=ROOT/f'models/fold{fold}_seed{seed}/{cond}/{model}';commit=root/'COMMIT.json';m=json.loads(commit.read_text())
   if m['status']!='selected' or sha(root/'selected.npz')!=m['selected_sha256']:raise ValueError('missing selected model '+str(root))
   out[f'{cond}|{model}']=sha(commit)
 if len(out)!=20:raise ValueError('incomplete cell model keys')
 return out

def stream_hashes(fold,seed,design_hash,scaler_hash):
 out={}
 for bank,condition in (('B0','X0'),('B1','X1'),('B3','X3')):
  folder=ROOT/f'models/fold{fold}_seed{seed}/streams/{bank}';mark=folder/'COMMIT.json';d=json.loads(mark.read_text());spec=d['spec']
  if d.get('status')!='pass' or sha(folder/'BC.npz')!=d['sha256'] or spec.get('design_sha256')!=design_hash or spec.get('scaler_sha256')!=scaler_hash or spec.get('expert_commits')!=bank_commits(fold,seed,condition):raise ValueError('expert stream dependency mismatch')
  out[bank]=sha(mark)
 return out

def verify_x0_forecast(fold,seed,d,root):
 from x0_clock4a import Source
 ref=Source(EX,fold,seed)
 if d.get('x0_parity')!=ref.summary():raise ValueError('X0 exact forecast receipt absent or stale')
 cal=json.loads((root/'calibration.json').read_text())['records']
 ref.check_calibration({('X0',arm):cal['X0|'+arm] for arm in ('F','A','N')})
 with np.load(root/'E.npz',allow_pickle=False) as z:ref.check_e(z)

def run(fold,seed,banks,gates):
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('forecast stage requires guard')
 frozen,dh=design();scaler_path=ROOT/f'models/fold{fold}_scalers.json';scaler_hash=sha(scaler_path);models=marker_hashes(fold,seed);streams=stream_hashes(fold,seed,dh,scaler_hash)
 source=EX/f'gate_hierarchical_moe_phase3a_20261221T222741Z/data/fold{fold}_seed{seed}_E.npz';cfg=EX/'gate_hierarchical_moe_phase3a_20261221T222741Z/CONFIG_FROZEN.json'
 if sha(cfg)!='c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8':raise ValueError('baseline config mismatch')
 artifact=f'data/fold{fold}_seed{seed}_E.npz';source_hash=json.loads(cfg.read_text())['artifact_sha256'][artifact]
 if sha(source)!=source_hash:raise ValueError('baseline breakout stream mismatch')
 months=[f'{2022+fold}-{m:02}' for m in range(1,13)];month_hash={}
 for month in months:
  path=ROOT/'features'/f'{month}.npz';mark=json.loads((ROOT/'features'/f'{month}.json').read_text())
  if sha(path)!=mark['sha256'] or frozen['feature_months'][month]!=mark['sha256']:raise ValueError('evaluation feature mismatch '+month)
  month_hash[month]=mark['sha256']
 spec={'design_sha256':dh,'fold':fold,'seed':seed,'scaler_sha256':scaler_hash,'model_commits':models,'expert_stream_commits':streams,'baseline_stream_sha256':source_hash,'feature_months':month_hash}
 fp=hashlib.sha256(json.dumps(spec,sort_keys=True,separators=(',',':')).encode()).hexdigest();root=ROOT/f'forecasts/fold{fold}_seed{seed}';marker=root/'COMMIT.json';target=root/'E.npz';calpath=root/'calibration.json'
 ref=None
 if 'predecessor_design_sha256' in frozen:
  from x0_clock4a import Source
  ref=Source(EX,fold,seed)
 if marker.exists():
  d=json.loads(marker.read_text())
  if d.get('status')!='pass' or d.get('spec')!=spec or d['fingerprint']!=fp or sha(target)!=d['E_sha256'] or sha(calpath)!=d['calibration_sha256']:raise ValueError('forecast commit mismatch')
  if ref is not None:verify_x0_forecast(fold,seed,d,root)
  return d
 root.mkdir(mode=0o700,parents=True,exist_ok=True)
 # An interrupted stage has no commit receipt; preserve its partial artifacts
 # and rebuild from the already authenticated model and feature inputs.
 for path in (target,calpath,root/'E.tmp.npz',root/'calibration.json.tmp'):
  if path.is_symlink():raise ValueError('unsafe uncommitted forecast artifact')
  if path.exists():os.replace(path,path.with_name(path.name+'.interrupted.'+uuid.uuid4().hex))
 train,masks,sc,views=fold_inputs(fold);mask=masks['C'];cviews={k:(x[mask],h[mask]) for k,(x,h) in views.items()}
 full=ref.build(banks['B0'],sc,logits,gates) if ref is not None else None
 x0=full.rows(train['t'][mask],*cviews['X0']) if full is not None else None
 cforecast=directional(cviews,banks,gates,x0=x0)
 for bank,condition in (('B0','X0'),('B1','X1'),('B3','X3')):
  with np.load(ROOT/f'models/fold{fold}_seed{seed}/streams/{bank}/BC.npz',allow_pickle=False) as z:
   if not np.array_equal(z['t_C'],train['t'][mask]) or not np.array_equal(z['p_C'],cforecast[(condition,'F')]['P']):raise ValueError('calibration expert stream mismatch')
 cal=calibrations(cforecast,train['y'][mask],np.ones(int(mask.sum()),dtype=bool))
 if ref is not None:ref.check_calibration(cal)
 caldata={'fold':fold,'seed':seed,'scope':'C scoring only; not used by trading','C_hits':int(mask.sum()),'records':{c+'|'+a:v for (c,a),v in cal.items()},'alias':{'X2|F':'X1|F'}}
 atomic(str(calpath.relative_to(ROOT)),caldata)
 del train,masks,views,cviews,cforecast,cal;gc.collect()
 chunks={k:[] for k in ('timestamp','X','h','U','L')}
 for month in months:
  with np.load(ROOT/'features'/f'{month}.npz',allow_pickle=False) as z:
   for k,name in [('timestamp','selected_timestamp'),('X',f'X_fold{fold}'),('h',f'h_fold{fold}'),('U','U'),('L','L')]:chunks[k].append(z[name])
 E={k:np.concatenate(v) for k,v in chunks.items()};del chunks;gc.collect()
 with np.load(source,allow_pickle=False) as z:
  if not np.array_equal(E['timestamp'],z['timestamp']) or not np.array_equal(E['h'],z['h']):raise ValueError('common E clock/context mismatch')
  b=z['B']
 eviews=inputs(E['X'],E['h'],E['U'],E['L'],sc)
 x0=full.rows(E['timestamp'],*eviews['X0']) if full is not None else None
 output=routed(eviews,banks,gates,b,x0=x0)
 arrays={'timestamp':E['timestamp'],'B':b}
 for cond in ('X0','X1','X2','X3'):
  for arm in ('F','A','N'):
   if (cond,arm)==('X2','F'):continue
   value=output[(cond,arm)];arrays[f'p_{cond}_{arm}']=value['p']
   if arm in ('A','N'):arrays[f'w_{cond}_{arm}']=value['weights']
 for bank,condition in (('B0','X0'),('B1','X1'),('B3','X3')):
  arrays[f'P_{bank}']=output[(condition,'F')]['P'];arrays[f'z_{bank}']=x0['z'] if bank=='B0' and x0 is not None else logits(banks[bank],eviews[condition][0])
  import torch
  if bank=='B0' and x0 is not None:
   if not np.array_equal(arrays['P_B0'],x0['P']):raise ValueError('X0 full-clock evaluation mismatch')
  elif not np.array_equal(torch.sigmoid(torch.from_numpy(arrays[f'z_{bank}'])).numpy(),arrays[f'P_{bank}']):raise ValueError('evaluation expert stream mismatch')
 if ref is not None:ref.check_e(arrays)
 tmp=root/'E.tmp.npz'
 with tmp.open('wb') as f:np.savez_compressed(f,**arrays);f.flush();os.fsync(f.fileno())
 os.replace(tmp,target)
 result={'status':'pass','fingerprint':fp,'spec':spec,'E_sha256':sha(target),'calibration_sha256':sha(calpath),'rows':len(b),'E_labels_accessed':False,'fixed_alias':{'X2|F':'X1|F'}}
 if ref is not None:
  result['x0_parity']=ref.summary()
  verify_x0_forecast(fold,seed,result,root)
 atomic(str(marker.relative_to(ROOT)),result);return result
