"""Frozen-bank B-only dense allocator fitting primitives; no E outcomes."""
import hashlib,json,os,uuid
from pathlib import Path
import numpy as np,torch
from clock import make_parts,supervised_mask
from mixture import gate
from fit_core import fit
from constant_gate import fit_constant
from bank import design,sha,atomic,arrays,P,A

def _selected(path,meta,fold,seed,name):
 if not path.is_file() or sha(path)!=meta['selected_sha256']:raise ValueError('allocator selected checksum')
 model=gate(fold,seed,name)
 with np.load(path,allow_pickle=False) as z:state={k:torch.from_numpy(z[k].copy()) for k in z.files}
 model.load_state_dict(state,strict=True);model.eval();return model

def _quarantine(path):
 if path.exists():
  q=P/'quarantine';q.mkdir(parents=True,exist_ok=True);os.replace(path,q/(path.name+'_'+uuid.uuid4().hex))

def fit_allocators(fold,seed):
 d,dh=design();bank=P/f'data/fold{fold}_seed{seed}_bank.npz';marker=json.loads((P/f'data/fold{fold}_seed{seed}_bank_COMMIT.json').read_text());assert sha(bank)==marker['sha256'];bank_hash=sha(bank)
 with np.load(bank,allow_pickle=False) as z:t=z['timestamp'];h=z['h'];logits=z['expert_logits']
 _,labels=arrays();ts=labels['timestamp'];parts=make_parts(json.loads((A/'split_manifest.json').read_text())['folds'][fold-1]);blocks=[]
 for name in ('B_fit','B_validation'):
  # The part-specific purge is applied before observed/target values are selected.
  rows=np.flatnonzero(supervised_mask(ts,*parts[name]));obs=labels['label_observed'][rows];y=labels['outcome'][rows];rows=rows[obs&np.isin(y,[1,2])];pos=np.searchsorted(t,ts[rows]);assert np.all(pos<len(t)) and np.array_equal(t[pos],ts[rows]);target=(labels['outcome'][rows]==1).astype(float);assert len(target) and len(np.unique(target))==2;blocks.append((h[pos],target,logits[pos]))
 expected=json.loads((P/'review/preflight.json').read_text())['training_part_counts'][fold-1]['hit_counts'];assert [len(x[1]) for x in blocks]==expected[2:4];fingerprint=hashlib.sha256(f'{dh}|{bank_hash}|{fold}|{seed}'.encode()).hexdigest();root=P/f'allocators/fold{fold}_seed{seed}';root.mkdir(parents=True,exist_ok=True);kpath=root/'K.json'
 if kpath.exists():k=json.loads(kpath.read_text());assert k['fingerprint']==fingerprint
 else:
  k=fit_constant(blocks[0][2],blocks[0][1]);k={key:(value.tolist() if isinstance(value,np.ndarray) else value) for key,value in k.items()};k.update(fold=fold,seed=seed,fingerprint=fingerprint,fit_hits=len(blocks[0][1]));atomic(kpath,k)
 for name in ('A','N'):
  path=root/name;selected=path/'selected.npz';commit=path/'COMMIT.json';key=hashlib.sha256(f'{fingerprint}|{name}'.encode()).hexdigest()
  if commit.exists():meta=json.loads(commit.read_text());assert meta['fingerprint']==key;model=_selected(selected,meta,fold,seed,name)
  else:
   _quarantine(selected);model,result=fit(fold,seed,name,blocks[0],blocks[1],fingerprint=key,checkpoint_dir=path/'checkpoints');tmp=path/'selected.tmp.npz';np.savez(tmp,**{k:v.detach().numpy() for k,v in model.state_dict().items()});os.replace(tmp,selected);meta={'fold':fold,'seed':seed,'model':name,'fingerprint':key,'bank_sha256':bank_hash,'selected_sha256':sha(selected),'fit_hits':len(blocks[0][1]),'validation_hits':len(blocks[1][1]),**result};atomic(commit,meta);check=_selected(selected,meta,fold,seed,name)
   for a,b in zip(model.parameters(),check.parameters()):assert torch.equal(a,b)
  print('ALLOCATOR_VERIFIED',fold,seed,name,meta['best_epoch'],flush=True)
 if sha(bank)!=bank_hash:raise ValueError('frozen expert bank changed during gate fitting')
 return {'fold':fold,'seed':seed,'bank_sha256':bank_hash,'constant_gate':k}
