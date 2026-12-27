"""Frozen Phase 4A wider experts and gates; no fitting or calibration."""
import hashlib,json
from pathlib import Path
import numpy as np
from experts import _network,_forward,_sigmoid,_mix
ROOT=Path(__file__).resolve().parents[1];P=ROOT.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';DESIGN='4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def readj(p):return json.loads(p.read_text())
def network(path,dims,marker_hash):
 marker=path/'COMMIT.json';m=readj(marker);data=path/'selected.npz'
 if sha(marker)!=marker_hash or sha(data)!=m['selected_sha256']:raise ValueError('Phase 4A selected checkpoint binding')
 with np.load(data,allow_pickle=False) as z:state={k:z[k] for k in z.files}
 net=_network(state,dims)
 if state:raise ValueError('unexpected model tensors')
 return net
class Models:
 def __init__(self):
  if sha(P/'DESIGN_FROZEN.json')!=DESIGN or readj(P/'SCIENCE_COMPLETE.json').get('status')!='pass':raise ValueError('Phase 4A scientific acceptance')
  scalers=P/'models/fold3_scalers.json';self.models={};self.scalers=readj(scalers)['scalers'];reference=None
  for seed in (42,43,44):
   f=P/'forecasts'/f'fold3_seed{seed}'/'COMMIT.json';spec=readj(f)['spec'];commits=spec['model_commits']
   if spec['design_sha256']!=DESIGN or spec['scaler_sha256']!=sha(scalers):raise ValueError('Phase 4A scaler provenance')
   if reference is not None and reference!=spec['scaler_sha256']:raise ValueError('seed scaler mismatch')
   reference=spec['scaler_sha256'];base=P/'models'/f'fold3_seed{seed}';banks={c:tuple(network(base/c/f'E{i}',(width,8,1),commits[c+'|E'+str(i)]) for i in range(1,5)) for c,width in (('X1',17),('X3',25))};gates={}
   for c,width in (('X1',13),('X2',21),('X3',21)):
    for arm in ('A','N'):gates[(c,arm)]=network(base/c/arm,(width,4) if arm=='A' else (width,8,4),commits[c+'|'+arm])
   self.models[seed]=(banks,gates)
 def transform(self,name,values):
  s=self.scalers[name];v=np.asarray(values,dtype=np.float64);m=np.asarray(s['mean']);sd=np.asarray(s['sd']);const=np.asarray(s['constant'],dtype=bool)
  if v.shape!=m.shape or sd.shape!=m.shape or const.shape!=m.shape or not np.isfinite(v).all() or np.any((sd<=0)&~const):raise ValueError('invalid scaler input')
  z=(v-m)/np.where(const,1.,sd);z[const]=0.;return z
 def predict(self,row,seed,reference):
  X=np.asarray(row['X0']);u=self.transform('price',row['price_extra']);l=self.transform('l1',row['L1']);x=self.transform('base',X);h=X[4:];banks,gates=self.models[seed];h1=np.r_[h,u];h2=np.r_[h1,l];expert_inputs={'X1':np.r_[x,u],'X3':np.r_[x,u,l]};experts={c:np.asarray([_sigmoid(_forward(net,expert_inputs[c])[0]) for net in banks[c]]) for c in ('X1','X3')};out={}
  for arm in ('F','A','N'):out[('X0',arm)]=reference[arm]
  for c in ('X1','X2','X3'):
   F=experts['X1' if c=='X2' else c];gate_input=h1 if c=='X1' else h2
   for arm in ('F','A','N'):
    item=_mix(F,None if arm=='F' else gates[(c,arm)],gate_input);out[(c,arm)]=item
  return out
