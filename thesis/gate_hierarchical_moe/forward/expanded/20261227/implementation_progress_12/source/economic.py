"""Frozen 5B economic-head and 5C neutral-slot inference; no model fitting."""
import hashlib,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];P=ROOT.parent/'gate_hierarchical_moe_phase5b_20261226T110718Z';DESIGN='d38fd35d64f9e1beaf01cb034f46d9623a766306d51098bb3b2966f9525a6e06'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def unit(name,kind):
 folder=P/'models/fold3'/name;c=json.loads((folder/'COMMIT.json').read_text());b=json.loads((folder/'binding.json').read_text());key='fold3_'+name
 if c.get('kind')!=kind or c.get('key')!=key or b.get('design_sha256')!=DESIGN or sha(folder/'payload.json')!=c.get('payload_sha256') or sha(folder/'binding.json')!=c.get('binding_sha256'):raise ValueError('economic unit binding '+name)
 return json.loads((folder/'payload.json').read_text())
def load():
 if sha(P/'DESIGN_FROZEN.json')!=DESIGN or json.loads((P/'PHASE5B_AMENDED_ACCEPTED.json').read_text()).get('status')!='PHASE5B_AMENDED_ACCEPTED':raise ValueError('economic predecessor acceptance')
 return Economic([unit('E'+str(j),'expert') for j in range(1,7)],unit('K4','allocator'),unit('K6','allocator'),unit('S','single_selection'))
class Economic:
 def __init__(self,heads,k4,k6,selection):
  if len(heads)!=6 or [x['expert'] for x in heads]!=list(range(1,7)):raise ValueError('head identity')
  self.scale=np.asarray([h['scale'] for h in heads]);self.gain=np.asarray([h['gain'] for h in heads]);self.w4=np.asarray(k4['weights']);self.w6=np.asarray(k6['weights']);self.selected=selection['single_expert']
  if self.scale.shape!=(6,) or self.gain.shape!=(6,) or self.w4.shape!=(4,) or self.w6.shape!=(6,) or not all(np.isfinite(a).all() for a in (self.scale,self.gain,self.w4,self.w6)) or np.any(self.scale<=0) or np.any((self.gain<0)|(self.gain>2)) or np.any(self.w4<0) or np.any(self.w6<0) or abs(self.w4.sum()-1)>1e-12 or abs(self.w6.sum()-1)>1e-12 or self.selected not in range(1,7):raise ValueError('economic parameters')
 def predict(self,signals):
  s=np.asarray(signals,dtype=np.float64)
  if s.shape!=(6,) or not np.isfinite(s).all():raise ValueError('economic signals')
  f=1./(1.+np.exp(-np.clip(s/self.scale,-3.,3.)*self.gain));active=s!=0.;count=int(active.sum());avg=float(np.sum(np.where(active,f,0.))/count) if count else .5;k4=float(np.sum(f[:4]*self.w4));k6=float(np.sum(f*self.w6));k4=.5 if np.all(f[:4]==.5) else k4;k6=.5 if np.all(f==.5) else k6;neutral=f.copy();neutral[4]=.5;k6n=float(np.sum(neutral*self.w6));k6n=.5 if np.all(neutral==.5) else k6n
  p={'E'+str(j+1):float(f[j]) for j in range(6)};p.update({'F4':float(f[:4].mean()),'Z6':float((f[:4].sum()+1.)/6.),'F6':float(f.mean()),'K4':k4,'K6':k6,'ACT6':avg,'S':float(f[self.selected-1]),'K6N':k6n})
  if not np.isfinite(list(p.values())).all() or any(not 0<=v<=1 for v in p.values()):raise ValueError('economic output')
  return p,f
