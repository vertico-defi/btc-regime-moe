"""Bar-driven forecast component. Feed-to-bar wiring is intentionally separate."""
import numpy as np
import torch
from study import MoE,STEP
from live_features import OnlineFeatures
from forward_ledger import Ledger

class Engine:
 def __init__(self,ledger_path,v1_path,linear_path):
  self.ledger=Ledger(ledger_path);self.features=OnlineFeatures(336);self.last_t=None
  self.v1=torch.load(v1_path,map_location='cpu',weights_only=False);self.model=MoE(16,8,True);self.model.load_state_dict(self.v1['model']);self.model.eval()
  self.linear_ck=torch.load(linear_path,map_location='cpu',weights_only=False);self.linear=torch.nn.Linear(16,1);self.linear.load_state_dict(self.linear_ck['model']);self.linear.eval()
 def gap(self):self.features.reset();self.last_t=None
 def bar(self,t_us,r,now_ns):
  if self.last_t is not None and t_us-self.last_t!=STEP:self.gap()
  self.last_t=t_us
  x=self.features.add(r)
  if x is None:return False
  if not np.isfinite(x).all():self.gap();return False
  def scale(ck):return torch.tensor(np.clip((x-ck['mean'])/ck['std'],-20,20).astype('float32')[None,:])
  with torch.no_grad():v=float(self.model(scale(self.v1)).item());lin=float(self.linear(scale(self.linear_ck)).item())
  return self.ledger.forecast(t_us*1000,{'v1':float(r['mid']+v),'persistence':float(r['mid']),'linear':float(r['mid']+lin)},now_ns)
 def outcome(self,decision_us,mid,now_ns):return self.ledger.outcome(decision_us*1000,{'midpoint':float(mid)},now_ns)
