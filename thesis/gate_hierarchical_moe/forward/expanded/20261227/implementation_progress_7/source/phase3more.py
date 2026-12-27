"""Additional frozen 3A/3B programs; no model fitting."""
import hashlib,json
from pathlib import Path
import numpy as np
from experts import _network,_forward,_sigmoid
ROOT=Path(__file__).resolve().parents[1];A=ROOT.parent/'gate_hierarchical_moe_phase3a_20261221T222741Z';B=ROOT.parent/'gate_hierarchical_moe_phase3b_20261222T220651Z';DA='c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8';DB='d5ea759d7e1f061b721b6bfab7923462ec415fa1ec623547a146377790d26774'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def readj(p):return json.loads(p.read_text())
class Models:
 def __init__(self,reference):
  if sha(A/'CONFIG_FROZEN.json')!=DA or sha(B/'CONFIG_FROZEN.json')!=DB:raise ValueError('Phase 3A/3B configuration identity')
  ca=readj(A/'CONFIG_FROZEN.json')['artifact_sha256'];cb=readj(B/'CONFIG_FROZEN.json')['artifact_sha256'];self.reference=reference;self.models={}
  for seed in (42,43,44):
   rel=f'allocators/fold3_seed{seed}/K.json';k=A/rel
   if sha(k)!=ca[rel]:raise ValueError('3A allocator identity')
   w=np.asarray(readj(k)['weights'],dtype=np.float64)
   if w.shape!=(4,) or not np.isfinite(w).all() or np.any(w<0) or abs(w.sum()-1)>1e-12:raise ValueError('3A allocator')
   nets={}
   for arm in ('Fj','Sj'):
    rel=f'fits/fold3_seed{seed}/{arm}';mark=B/rel/'COMMIT.json';selected=B/rel/'selected.npz';m=readj(mark)
    if sha(mark)!=cb[rel+'/COMMIT.json'] or sha(selected)!=cb[rel+'/selected.npz'] or m['selected_sha256']!=sha(selected):raise ValueError('3B selected model')
    with np.load(selected,allow_pickle=False) as z:state={k:z[k] for k in z.files}
    nets[arm]=tuple(_network(state,(9,8,1),f'bank.{i}.') for i in range(4)) if arm=='Fj' else _network(state,(9,40,1),'single.')
    if state:raise ValueError('3B unexpected tensor')
   self.models[seed]=(w,nets)
 def predict(self,row,seed,base,h,phase2):
  f=row['original'];raw=np.asarray([f[k] for k in ('T','Z','J','R')]);ctx=np.asarray(h);m=self.reference.models;x=(np.r_[raw,ctx]-m._mean)/m._scale;x[m._constant]=0.;weights,nets=self.models[seed];F=np.asarray(base['F']['experts']);more=m.predict(raw,ctx,seed);a={'E'+str(j+1):float(F[j]) for j in range(4)};a.update({'K':float(np.sum(F*weights)),'U':phase2['U']});fj=np.asarray([_sigmoid(_forward(net,x)[0]) for net in nets['Fj']]);b={'Ff':base['F']['p'],'Sf':base['S']['p'],'Af':more['Af']['p'],'Nf':more['Nf']['p'],'Fj':float(np.sum(fj*.25)),'Sj':float(_sigmoid(_forward(nets['Sj'],x)[0])),'U':phase2['U']}
  if not np.isfinite(list(a.values())+list(b.values())).all() or any(not 0<=z<=1 for z in list(a.values())+list(b.values())):raise ValueError('3A/3B outputs')
  return a,b
