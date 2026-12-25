"""Selected X1H gates with immutable per-epoch checkpoint chains."""
import json,os,tempfile,uuid
from pathlib import Path
import numpy as np
import gate_bridge5a as gate
from epoch_store5a import EpochStore
from hmmfit5a import sha,_write_once

def fit(root,key,training,design_sha,upstream_sha,guard,event=lambda v:None):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('gate fit requires guard')
 if key.inherited or key.condition!='X1H':raise ValueError('only X1H gates may be fitted')
 design=root/'DESIGN_FROZEN.json'
 if design.is_symlink() or not design.is_file() or sha(design)!=design_sha:raise ValueError('verified frozen design required')
 folder=root/'models'/key.name;epochs=folder/'epochs';epochs.mkdir(parents=True,mode=0o700,exist_ok=True)
 if folder.resolve()!=folder or root not in folder.parents:raise ValueError('unsafe gate path')
 fp=gate.fingerprint(key,training['B_fit'],training['B_validation'],design_sha256=design_sha,upstream_sha256=upstream_sha)
 store=EpochStore(root,epochs,key,fp);state=store.load();marker=folder/'COMMIT.json';selected=folder/'selected.npz'
 if marker.exists():
  if marker.is_symlink() or selected.is_symlink():raise ValueError('unsafe selected gate')
  meta=json.loads(marker.read_text())
  if meta['fingerprint']!=fp or meta['checkpoint_head']!=store.head or meta['checkpoint_epoch']!=store.epoch or meta['selected_sha256']!=sha(selected):raise ValueError('selected gate provenance changed')
  with np.load(selected,allow_pickle=False) as z:gate.restore_gate(key,{n:z[n].copy() for n in z.files})
  return meta
 def save(epoch):
  if guard() is not True:raise RuntimeError('guard lost')
  store.save(epoch);event({'phase':'gate_fit','key':key.name,'epoch':epoch['epoch'],'best_epoch':epoch['best_epoch'],'train_loss':epoch['history'][-1]['train_loss'],'validation_loss':epoch['history'][-1]['validation_loss']})
 net,info=gate.fit_gate(key,training['B_fit'],training['B_validation'],design_sha256=design_sha,upstream_sha256=upstream_sha,on_epoch=save,resume=state)
 if guard() is not True:raise RuntimeError('guard lost')
 if selected.is_symlink():raise ValueError('unsafe selected state')
 if selected.exists():os.rename(selected,selected.with_name(selected.name+'.interrupted.'+uuid.uuid4().hex))
 fd,tmp=tempfile.mkstemp(dir=folder,prefix='.selected-',suffix='.npz')
 try:
  with os.fdopen(fd,'wb') as f:np.savez_compressed(f,**{n:v.detach().cpu().numpy() for n,v in net.state_dict().items()});f.flush();os.fsync(f.fileno())
  os.link(tmp,selected)
 finally:Path(tmp).unlink(missing_ok=True)
 with np.load(selected,allow_pickle=False) as z:restored=gate.restore_gate(key,{n:z[n].copy() for n in z.files})
 for n,v in net.state_dict().items():
  if not np.array_equal(v.detach().numpy(),restored.state_dict()[n].detach().numpy()):raise ValueError('selected gate serialization')
 meta={'status':'selected','key':key.name,'fingerprint':fp,'design_sha256':design_sha,'upstream_sha256':upstream_sha,'checkpoint_head':store.head,'checkpoint_epoch':store.epoch,'selected_sha256':sha(selected),**info}
 _write_once(marker,(json.dumps(meta,sort_keys=True,allow_nan=False)+'\n').encode());return meta
