"""Matched nonlinear head versus two-head mixture on the same temporal encoder."""
import torch
from torch import nn
from torch.nn import functional as F
from temporal_moe_models import DILATIONS
class Encoder(nn.Module):
 def __init__(self):
  super().__init__();self.convs=nn.ModuleList([nn.Conv1d(18,6,3)]+[nn.Conv1d(6,6,3,dilation=d) for d in DILATIONS[1:]])
 def forward(self,x):
  z=x.transpose(1,2)
  for conv,dilation in zip(self.convs,DILATIONS):z=torch.tanh(conv(F.pad(z,(2*dilation,0))))
  return z[:,:,-1]
class SingleHead(nn.Module):
 def __init__(self):super().__init__();self.encoder=Encoder();self.head=nn.Sequential(nn.Linear(6,8),nn.Tanh(),nn.Linear(8,1))
 def forward(self,x):return self.head(self.encoder(x))
class TwoHeads(nn.Module):
 def __init__(self):super().__init__();self.encoder=Encoder();self.heads=nn.ModuleList([nn.Sequential(nn.Linear(6,3),nn.Tanh(),nn.Linear(3,1)) for _ in range(2)]);self.router=nn.Linear(6,2)
 def components(self,x):
  h=self.encoder(x);return torch.cat([q(h) for q in self.heads],dim=1),self.router(h).softmax(1)
 def forward(self,x):
  heads,weights=self.components(x);return (heads*weights).sum(1,keepdim=True)
def create(name):return {'single_head':SingleHead,'two_heads':TwoHeads}[name]()
def counts():
 r={k:sum(p.numel() for p in create(k).parameters()) for k in ('single_head','two_heads')};assert r=={'single_head':851,'two_heads':850},r;return r
