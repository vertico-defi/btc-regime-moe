"""Authenticated P3A starting states and B-only Phase 3B fit adapter."""
import hashlib,json,os,uuid
from pathlib import Path
import numpy as np,torch
import phase3b_data
from clock import make_parts
from training_data import training_rows,apply_scaler
from phase3b_joint import fit,System,digest,atomic_json
from phase3b_registry import TASKS
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];P3A=ROOT/'experiments/gate_hierarchical_moe_phase3a_20261221T222741Z';P1=ROOT/'experiments/gate_hierarchical_moe';P2=ROOT/'experiments/gate_hierarchical_moe_phase2_20261221T095433Z'
P3A_CONFIG='c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8'

def frozen_design():
 p=P/'DESIGN_FROZEN.json'
 if not p.is_file():raise RuntimeError('complete Phase 3B design must be frozen before real fitting')
 d=json.loads(p.read_text())
 if d.get('status')!='frozen_complete' or not d.get('complete_driver_fixture_sha256'):raise ValueError('incomplete Phase 3B design')
 changed={name:{'old_sha256':h,'new_sha256':digest(P/'code'/name)} for name,h in d['code_sha256'].items() if digest(P/'code'/name)!=h}
 if changed:
  repair=json.loads((P/'review/code_repair.json').read_text())
  if repair.get('design_sha256')!=digest(p) or repair.get('files')!=changed or repair.get('status')!='verified':raise ValueError('unverified frozen implementation repair')
  inventory={q.name:digest(q) for q in sorted((P/'code').glob('*.py'))}
  for name in ('integration_tests.json','integration_fixture.json'):
   receipt=json.loads((P/'review'/name).read_text())
   if receipt.get('status')!='pass' or receipt.get('code_sha256')!=inventory or receipt.get('launcher_sha256')!=digest(P/'run_phase3b.sh'):raise ValueError('repair validation stale: '+name)
 return d,digest(p)

def start_states(fold,seed):
 cfg=P3A/'CONFIG_FROZEN.json'
 if digest(cfg)!=P3A_CONFIG:raise ValueError('Phase 3A configuration mismatch')
 inputs=json.loads(cfg.read_text())['artifact_sha256'];states={};hashes={}
 for name in ('E1','E2','E3','E4','S'):
  rel=f'models/fold{fold}_seed{seed}/{name}/selected.npz';path=P3A/rel
  if digest(path)!=inputs[rel]:raise ValueError('inherited selected model mismatch: '+rel)
  with np.load(path,allow_pickle=False) as z:states[name]={k:torch.from_numpy(z[k].copy()) for k in z.files}
  hashes[name]=inputs[rel]
 return states,hashes

def samples(fold,seed):
 pre=json.loads((P/'review/preflight.json').read_text());auth=json.loads((P/'review/phase3a_authentication.json').read_text())
 if pre.get('status')!='pass' or auth.get('status')!='pass':raise ValueError('authenticated preflight required')
 features,labels=phase3b_data.arrays();parts,computed=phase3b_data.verify_scaler(fold,features,labels);scaler_path=P3A/f'models/fold{fold}_scaler.json';cfg=json.loads((P3A/'CONFIG_FROZEN.json').read_text());rel=scaler_path.relative_to(P3A).as_posix()
 if digest(scaler_path)!=cfg['artifact_sha256'][rel]:raise ValueError('inherited A scaler checksum')
 raw=json.loads(scaler_path.read_text());sc={k:np.asarray(raw[k],dtype=bool if k=='constant' else np.float64) for k in ('mean','scale','constant')}
 for key in ('mean','scale'):
  if not np.allclose(sc[key],computed[key],rtol=0,atol=1e-12):raise ValueError('inherited scaler mismatch: '+key)
 if not np.array_equal(sc['constant'],computed['constant']):raise ValueError('inherited constant columns mismatch')
 p2config=P2/'CONFIG_FROZEN.json';headpath=P2/'HEAD_FIT_CONFIG.json'
 if digest(p2config)!='dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5' or digest(headpath)!=json.loads(p2config.read_text())['artifact_sha256']['HEAD_FIT_CONFIG.json']:raise ValueError('Phase 2 transform configuration mismatch')
 head=json.loads(headpath.read_text());tf=P1/f'runs/phase1/fold{fold}_seed{seed}/transforms.json'
 if digest(tf)!=head['dependencies']['transform_hashes'][f'fold{fold}_seed{seed}']:raise ValueError('frozen transform mismatch')
 trans=json.loads(tf.read_text());blocks=[]
 for part in ('B_fit','B_validation'):
  r=training_rows(features,labels,*parts[part],trans['mean'],trans['std']);blocks.append((apply_scaler(r['X'],sc),r['h'],r['target'],r['timestamp']))
 expected=pre['training_part_counts'][fold-1]['hit_counts'][2:4]
 if [len(x[2]) for x in blocks]!=expected or any(len(np.unique(x[2]))!=2 for x in blocks):raise ValueError('B support mismatch')
 return blocks,digest(scaler_path),digest(tf)

def fit_cell(fold,seed):
 design,dh=frozen_design();states,starts=start_states(fold,seed);blocks,scaler,transform=samples(fold,seed);train=blocks[0][:3];valid=blocks[1][:3];records=[]
 rowhash=hashlib.sha256(blocks[0][3].tobytes()+blocks[1][3].tobytes()).hexdigest()
 for arm in TASKS:
  spec={'design':dh,'fold':fold,'seed':seed,'arm':arm,'starts':starts,'scaler':scaler,'transform':transform,'B_timestamp_sha256':rowhash};fingerprint=hashlib.sha256(json.dumps(spec,sort_keys=True,separators=(',',':')).encode()).hexdigest();root=P/f'fits/fold{fold}_seed{seed}/{arm}';root.mkdir(parents=True,exist_ok=True);target=root/'selected.npz';marker=root/'COMMIT.json'
  if marker.exists():
   meta=json.loads(marker.read_text())
   if meta['fingerprint']!=fingerprint or digest(target)!=meta['selected_sha256']:raise ValueError('fit receipt mismatch: '+str(root))
   net=System(fold,seed,arm,states)
   with np.load(target,allow_pickle=False) as z:net.load_state_dict({k:torch.from_numpy(z[k].copy()) for k in z.files},strict=True)
  else:
   if target.exists():
    quarantine=P/'quarantine';quarantine.mkdir(exist_ok=True);os.replace(target,quarantine/(f'{fold}_{seed}_{arm}_selected_{uuid.uuid4().hex}.npz'))
   net,result=fit(fold,seed,arm,states,train,valid,fingerprint=fingerprint,checkpoint_dir=root/'checkpoints');tmp=root/'selected.tmp.npz';np.savez(tmp,**{k:v.detach().numpy() for k,v in net.state_dict().items()});os.replace(tmp,target);meta={'fold':fold,'seed':seed,'arm':arm,'fingerprint':fingerprint,'inputs':spec,'selected_sha256':digest(target),'fit_hits':len(train[2]),'validation_hits':len(valid[2]),**result};atomic_json(marker,meta)
   check=System(fold,seed,arm,states)
   with np.load(target,allow_pickle=False) as z:check.load_state_dict({k:torch.from_numpy(z[k].copy()) for k in z.files},strict=True)
   if any(not torch.equal(a,b) for a,b in zip(net.parameters(),check.parameters())):raise ValueError('selected reload mismatch')
  records.append(meta);print('PHASE3B_FIT_VERIFIED',fold,seed,arm,meta['best_epoch'],flush=True)
 byarm={x['arm']:x for x in records};initial=[byarm[a]['history'][0]['validation_loss'] for a in ('Af','Nf','Fj','Aj','Nj')]
 if not np.allclose(initial,initial[0],rtol=0,atol=1e-14):raise ValueError('epoch-zero mixture loss mismatch')
 xx,hh,yy=(torch.from_numpy(np.ascontiguousarray(v)) for v in valid)
 with torch.no_grad():sf=float(System(fold,seed,'Sj',states).loss(xx,hh,yy))
 if not np.isclose(sf,byarm['Sj']['history'][0]['validation_loss'],rtol=0,atol=1e-14):raise ValueError('epoch-zero single loss mismatch')
 oldconfig=json.loads((P3A/'CONFIG_FROZEN.json').read_text());prefix={}
 for arm in ('Af','Nf'):
  oldpath=P3A/f'allocators/fold{fold}_seed{seed}/{arm[0]}/COMMIT.json';rel=oldpath.relative_to(P3A).as_posix()
  if digest(oldpath)!=oldconfig['artifact_sha256'][rel]:raise ValueError('historical gate history checksum')
  old=json.loads(oldpath.read_text())['history'];new=byarm[arm]['history'];count=min(len(old),len(new)-1);differences=[abs(new[i+1]['validation_loss']-old[i]['validation_loss']) for i in range(count)];largest=max(differences,default=0.)
  if largest>1e-8:raise ValueError('historical frozen-gate validation prefix mismatch: '+arm)
  prefix[arm]={'epochs_compared':count,'max_abs_validation_loss_difference':largest}
 atomic_json(P/f'fits/fold{fold}_seed{seed}/INITIALIZATION.json',{'status':'pass','fold':fold,'seed':seed,'five_epoch_zero_mixture_losses':initial,'single_epoch_zero_loss':sf,'phase3a_frozen_gate_prefixes':prefix})
 return records
