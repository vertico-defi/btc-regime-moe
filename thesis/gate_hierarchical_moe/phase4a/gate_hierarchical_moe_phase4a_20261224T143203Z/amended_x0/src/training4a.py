"""Phase 4A frozen-design training orchestration. No stage executes on import."""
import hashlib,json,os,uuid
from pathlib import Path
from datetime import datetime
import numpy as np
import torch
from inputs4a import ROOT,EX
from feature_stage4a import MONTHS,sha,atomic
from training_labels4a import training_labels,PURGE
from model_inputs4a import training_scalers,inputs
from fit_core4a import fit
from mixture4a import expert,gate

def ms(v):return int(datetime.fromisoformat(v.replace('Z','+00:00')).timestamp()*1000)

def design():
 p=ROOT/'DESIGN_FROZEN.json'
 if not p.is_file():raise RuntimeError('model fitting requires the complete scientific design freeze')
 d=json.loads(p.read_bytes())
 if d.get('status')!='frozen_complete' or d.get('pipeline_integrated') is not True:raise ValueError('incomplete scientific design')
 expected={p.name for p in (ROOT/'phase4a_runner/src').glob('*.py')}
 if set(d['code_sha256'])!=expected or sha(ROOT/'phase4a_runner/launch.sh')!=d['launcher_sha256']:raise ValueError('incomplete frozen code manifest')
 for name,want in d['code_sha256'].items():
  path=ROOT/'phase4a_runner/src'/name
  if path.is_symlink() or sha(path)!=want:raise ValueError('frozen implementation changed '+name)
 from x0_seal4a import verify_active
 if verify_active(ROOT)!=sha(p):raise ValueError('X0 amended design seal changed')
 return d,sha(p)

def fold_inputs(fold):
 if fold not in (1,2,3):raise ValueError('invalid fold')
 frozen,_=design()
 from support_counts4a import authenticate_labels
 labels_identity=authenticate_labels()
 if labels_identity['sha256']!='8e98702db26f364985e5d0ac5999c1dd8ee40a229e95f95a7df61834184670d4':raise ValueError('training label source identity')
 split=EX/'gate_hierarchical_moe/split_manifest.json'
 if sha(split)!='cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f':raise ValueError('split mismatch')
 cell=json.loads(split.read_text())['folds'][fold-1];parts={k:tuple(map(ms,cell[k])) for k in ('A','B','C','E')};e_start=parts['E'][0]
 chunks={k:[] for k in ('t','X','h','U','L')}
 for month in MONTHS:
  # E is a whole calendar year; never read its feature month in this training loader.
  if int(month[:4])>=2022+fold:break
  path=ROOT/'features'/f'{month}.npz';r=json.loads((ROOT/'features'/f'{month}.json').read_text())
  if sha(path)!=r['sha256'] or frozen['feature_months'][month]!=r['sha256']:raise ValueError('unverified feature month '+month)
  with np.load(path,allow_pickle=False) as z:
   for key,col in [('t','selected_timestamp'),('X',f'X_fold{fold}'),('h',f'h_fold{fold}'),('U','U'),('L','L')]:chunks[key].append(z[col])
 out={key:np.concatenate(value) for key,value in chunks.items()};t=out['t']
 if np.any(np.diff(t)<=0) or (len(t) and t[-1]>=e_start):raise ValueError('training clock crosses evaluation')
 labels=training_labels(t,parts['A'][0],e_start,e_start);pos=np.searchsorted(t,labels['timestamp'])
 if np.any(pos>=len(t)) or not np.array_equal(t[pos],labels['timestamp']):raise ValueError('label clock mismatch')
 for key in chunks:out[key]=out[key][pos]
 t=out['t'];observed=labels['observed'];y=labels['outcome'];out['y']=(y==1).astype(np.float64);masks={}
 for name in ('A','B'):
  lo,hi=parts[name];cut=lo+(hi-lo)*85//100
  for part,a,b in [('fit',lo,cut),('validation',cut,hi)]:
   mask=(t>=a)&(t+PURGE<b)&observed&np.isin(y,[1,2]);
   if np.unique(out['y'][mask]).size!=2:raise ValueError('supervised class support missing')
   masks[f'{name}_{part}']=mask
 lo,hi=parts['C'];masks['C']=(t>=lo)&(t+PURGE<hi)&observed&np.isin(y,[1,2])
 if np.unique(out['y'][masks['C']]).size!=2:raise ValueError('calibration class support missing')
 sc=training_scalers(out['X'],out['U'],out['L'],masks['A_fit']);views=inputs(out['X'],out['h'],out['U'],out['L'],sc)
 return out,masks,sc,views

def save_scalers(fold,sc,mask,design_hash):
 target=ROOT/f'models/fold{fold}_scalers.json';payload={'fold':fold,'design':design_hash,'A_fit_hits':int(mask.sum()),'scalers':{name:{k:v.tolist() for k,v in values.items()} for name,values in sc.items()}}
 if target.exists():
  if json.loads(target.read_text())!=payload:raise ValueError('scaler mismatch')
 else:atomic(str(target.relative_to(ROOT)),payload)
 return sha(target)

def selected(path,net):
 state=net.state_dict();p=path/'selected.npz';tmp=path/'selected.tmp.npz';path.mkdir(parents=True,exist_ok=True)
 if (path/'COMMIT.json').exists():raise ValueError('cannot replace a committed selected model')
 for old in (p,tmp,path/'COMMIT.json.tmp'):
  if old.is_symlink():raise ValueError('unsafe uncommitted selected model')
  if old.exists():os.replace(old,old.with_name(old.name+'.interrupted.'+uuid.uuid4().hex))
 with tmp.open('wb') as f:np.savez(f,**{k:v.detach().numpy() for k,v in state.items()});f.flush();os.fsync(f.fileno())
 os.replace(tmp,p)
 with np.load(p,allow_pickle=False) as z:
  for key,val in state.items():
   if not np.array_equal(z[key],val.detach().numpy()):raise ValueError('selected checkpoint verification')
 return sha(p)

def restore(path,net,fingerprint):
 marker=json.loads((path/'COMMIT.json').read_text());p=path/'selected.npz'
 if marker['fingerprint']!=fingerprint or sha(p)!=marker['selected_sha256']:raise ValueError('checkpoint marker mismatch')
 with np.load(p,allow_pickle=False) as z:net.load_state_dict({k:torch.from_numpy(z[k].copy()) for k in z.files},strict=True)
 net.eval();return net

def data_hash(values):
 h=hashlib.sha256()
 for value in values:
  x=np.ascontiguousarray(value)
  h.update(str(x.dtype).encode());h.update(json.dumps(x.shape).encode());h.update(memoryview(x).cast('B'))
 return h.hexdigest()

def do_fit(fold,seed,kind,condition,train,valid,base_hash,scaler_hash,keys,adopter=None):
 model_id=kind;net=gate(fold,seed,kind,condition) if kind in ('A','N') else expert(fold,seed,kind,condition)
 ident={'design':base_hash,'scaler':scaler_hash,'fold':fold,'seed':seed,'condition':condition,'model':kind,'training_sha256':data_hash((*train,keys[0])),'validation_sha256':data_hash((*valid,keys[1]))}
 fingerprint=hashlib.sha256(json.dumps(ident,sort_keys=True).encode()).hexdigest()
 path=ROOT/f'models/fold{fold}_seed{seed}/{condition}/{kind}'
 if adopter is not None and adopter(ROOT,ident,fingerprint,path) and not (path/'COMMIT.json').is_file():
  raise ValueError('incomplete adoption')
 if (path/'COMMIT.json').exists():return restore(path,net,fingerprint)
 def progress(epoch):
  completed=sum(len(list((ROOT/'models').glob(f'fold*_seed*/{condition}/*/COMMIT.json'))) for condition in ('X0','X1','X2','X3'))
  atomic('phase4a_status.json',{'phase':'model_fitting','fold':fold,'seed':seed,'condition':condition,'model':kind,'completed_selected_models':completed,'expected_selected_models':180,**epoch})
 net,details=fit(fold,seed,model_id,train,valid,condition=condition,fingerprint=fingerprint,checkpoint_dir=path/'checkpoints',on_epoch=progress)
 chosen=selected(path,net);atomic(str((path/'COMMIT.json').relative_to(ROOT)),{'status':'selected','fingerprint':fingerprint,'selected_sha256':chosen,'ident':ident,'best_epoch':details['best_epoch'],'final_epoch':details['final_epoch'],'history':details['history']})
 return restore(path,net,fingerprint)

def logits(nets,X):
 outputs=[]
 with torch.no_grad():
  for net in nets:
   values=[];net.eval()
   for i in range(0,len(X),32768):values.append(net(torch.from_numpy(np.ascontiguousarray(X[i:i+32768]))).numpy().reshape(-1))
   outputs.append(np.concatenate(values) if values else np.empty(0))
 return np.column_stack(outputs)

def bank_commits(fold,seed,condition):
 result={}
 for i in range(1,5):
  path=ROOT/f'models/fold{fold}_seed{seed}/{condition}/E{i}'
  marker=path/'COMMIT.json';item=json.loads(marker.read_text())
  if item.get('status')!='selected' or sha(path/'selected.npz')!=item['selected_sha256']:raise ValueError('expert bank integrity failure')
  result[f'E{i}']=sha(marker)
 return result

def seal_training_stream(fold,seed,bank,condition,nets,out,masks,views,design_hash,scaler_hash,full=None):
 """Seal B/C supervised keys and frozen expert outputs before gate fitting."""
 refs=bank_commits(fold,seed,condition);folder=ROOT/f'models/fold{fold}_seed{seed}/streams/{bank}';data=folder/'BC.npz';marker=folder/'COMMIT.json'
 spec={'design_sha256':design_hash,'scaler_sha256':scaler_hash,'fold':fold,'seed':seed,'bank':bank,'condition':condition,'expert_commits':refs}
 if full is not None:
  if (bank,condition)!=('B0','X0'):raise ValueError('full clock only applies to X0')
  spec['inference']='full-clock-before-selection-v1'
 if marker.exists():
  receipt=json.loads(marker.read_text())
  if receipt.get('status')!='pass' or receipt.get('spec')!=spec or sha(data)!=receipt.get('sha256'):raise ValueError('expert stream integrity failure')
 else:
  folder.mkdir(parents=True,mode=0o700,exist_ok=True);tmp=folder/'BC.tmp.npz'
  for path in (data,tmp,folder/'COMMIT.json.tmp'):
   if path.is_symlink():raise ValueError('unsafe uncommitted expert stream')
   if path.exists():os.replace(path,path.with_name(path.name+'.interrupted.'+uuid.uuid4().hex))
  X=views[condition][0];arrays={}
  for split in ('B_fit','B_validation','C'):
   mask=masks[split];t=np.asarray(out['t'][mask],dtype='i8')
   if full is not None:
    r=full.rows(t,X[mask],views[condition][1][mask]);z=r['z'];p=r['P']
   else:
    z=logits(nets,X[mask]);p=torch.sigmoid(torch.from_numpy(z)).numpy()
   if len(t)==0 or np.any(np.diff(t)<=0) or z.shape!=(len(t),4) or not np.isfinite(z).all():raise ValueError('expert stream keys or logits')
   arrays['t_'+split]=t;arrays['z_'+split]=z;arrays['p_'+split]=p
  with tmp.open('wb') as f:np.savez_compressed(f,**arrays);f.flush();os.fsync(f.fileno())
  os.replace(tmp,data);atomic(str(marker.relative_to(ROOT)),{'status':'pass','spec':spec,'sha256':sha(data)})
 with np.load(data,allow_pickle=False) as z:
  result={k:z[k] for k in z.files}
 for split in ('B_fit','B_validation','C'):
  if not np.array_equal(result['t_'+split],out['t'][masks[split]]):raise ValueError('expert stream key mismatch')
  if full is not None:
   m=masks[split];r=full.rows(out['t'][m],views[condition][0][m],views[condition][1][m])
   from x0_clock4a import exact
   exact(result['z_'+split],r['z'],split+' stored expert logits')
   exact(result['p_'+split],r['P'],split+' stored expert probabilities')
  elif not np.array_equal(result['p_'+split],torch.sigmoid(torch.from_numpy(result['z_'+split])).numpy()):raise ValueError('expert stream probability mismatch')
 return result,refs

def fit_cell(fold,seed):
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('model fits require guard')
 frozen,dh=design();adopter=None
 if 'predecessor_design_sha256' in frozen:
  from x0_adopt4a import adopt_if_eligible as adopter
  from x0_clock4a import Source
 out,masks,sc,views=fold_inputs(fold);sh=save_scalers(fold,sc,masks['A_fit'],dh);y=out['y'];banks={};streams={};bank_refs={}
 for bank,condition in (('B0','X0'),('B1','X1'),('B3','X3')):
  X=views[condition][0];tr=masks['A_fit'];va=masks['A_validation']
  banks[bank]=[do_fit(fold,seed,f'E{i}',condition,(X[tr],y[tr]),(X[va],y[va]),dh,sh,(out['t'][tr],out['t'][va]),adopter) for i in range(1,5)]
  full=Source(EX,fold,seed).build(banks[bank],sc,logits) if bank=='B0' and adopter is not None else None
  streams[bank],bank_refs[bank]=seal_training_stream(fold,seed,bank,condition,banks[bank],out,masks,views,dh,sh,full)
  del full
 gates={}
 for condition,bank in (('X0','B0'),('X1','B1'),('X2','B1'),('X3','B3')):
  X,H=views[condition];tr=masks['B_fit'];va=masks['B_validation'];ztr=streams[bank]['z_B_fit'];zva=streams[bank]['z_B_validation']
  for kind in ('A','N'):
   gates[(condition,kind)]=do_fit(fold,seed,kind,condition,(H[tr],y[tr],ztr),(H[va],y[va],zva),dh,sh,(out['t'][tr],out['t'][va]),adopter)
   if bank_commits(fold,seed,condition if condition!='X2' else 'X1')!=bank_refs[bank]:raise ValueError('expert bank changed during gate fitting')
 return banks,gates
