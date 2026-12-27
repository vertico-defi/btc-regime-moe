"""Frozen crossed-seed 4B/5A gate inference; no fitting or calibration."""
import hashlib,json
from pathlib import Path
import numpy as np
from experts import _network,_forward,_sigmoid,_mix
ROOT=Path(__file__).resolve().parents[1];B=ROOT.parent/'gate_hierarchical_moe_phase4b_20261225T084552Z';A=ROOT.parent/'gate_hierarchical_moe_phase5a_20261225T152253Z';DB='d92f9589fd07c25f75a79e674e5bc9cd6951b46c9736bee8865d7bfdc347baa7';DA='54c2b5da917c6bd0b1be1d1ae61b229ebadfe2c595d1b8b99248bf7ffc402cd9'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def readj(p):return json.loads(p.read_text())
def load_gate(root,key,dims,design):
 marker=root/'models'/key/'COMMIT.json';selected=marker.parent/'selected.npz';m=readj(marker);f=readj(root/'forecasts'/key/'COMMIT.json')
 if m.get('status')!='selected' or m.get('key')!=key or m.get('design_sha256')!=design or sha(selected)!=m['selected_sha256'] or f.get('status')!='pass' or f['spec']['model_commit_sha256']!=sha(marker):raise ValueError('crossed gate binding '+key)
 with np.load(selected,allow_pickle=False) as z:state={k:z[k] for k in z.files}
 net=_network(state,dims)
 if state:raise ValueError('unexpected gate tensors')
 return net
class Models:
 def __init__(self,expanded):
  if sha(B/'DESIGN_FROZEN.json')!=DB or readj(B/'PHASE4B_COMPLETE.json').get('status')!='PHASE4B_COMPLETE' or sha(A/'DESIGN_FROZEN.json')!=DA or readj(A/'correction_v1/AMENDED_ACCEPTANCE.json').get('status')!='PHASE5A_AMENDED_ACCEPTED':raise ValueError('crossed predecessor acceptance')
  self.expanded=expanded;self.gates={}
  for e in (42,43,44):
   for g in (42,43,44):
    for c,w in (('X1',13),('X2',21)):
     for arm in ('A','N'):
      if e==g:self.gates[('4B',e,g,c,arm)]=expanded.models[e][1][(c,arm)]
      else:
       key=f'fold3_e{e}_g{g}_{c}_{arm}_p20';self.gates[('4B',e,g,c,arm)]=load_gate(B,key,(w,4) if arm=='A' else (w,8,4),DB)
    for arm in ('A','N'):
     key=f'fold3_e{e}_g{g}_X1H_{arm}_p20';self.gates[('5A',e,g,'X1H',arm)]=load_gate(A,key,(19,4) if arm=='A' else (19,8,4),DA)
 def predict(self,row,q,e):
  X=np.asarray(row['X0']);u=self.expanded.transform('price',row['price_extra']);l=self.expanded.transform('l1',row['L1']);x=self.expanded.transform('base',X);h=X[4:];h1=np.r_[h,u];h2=np.r_[h1,l];hh=np.r_[h1,q];banks=self.expanded.models[e][0];F=np.asarray([_sigmoid(_forward(net,np.r_[x,u])[0]) for net in banks['X1']]);out={}
  for g in (42,43,44):
   for c,hv in (('X1',h1),('X2',h2)):
    for arm in ('A','N'):out[('4B',c,arm,g)]=_mix(F,self.gates[('4B',e,g,c,arm)],hv)
   for arm in ('A','N'):
    out[('5A','X1',arm,g)]=out[('4B','X1',arm,g)]
    out[('5A','X1H',arm,g)]=_mix(F,self.gates[('5A',e,g,'X1H',arm)],hh)
  return out
