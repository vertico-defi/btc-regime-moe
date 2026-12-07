"""Frozen temporal generalist plus full trainable temporal specialist."""
import torch
from torch import nn
from temporal_moe_models import TemporalExpert
class FullExperts(nn.Module):
 def __init__(self,generalist,seed):
  super().__init__();self.generalist=generalist
  for p in self.generalist.parameters():p.requires_grad_(False)
  torch.manual_seed(seed+10000);self.specialist=TemporalExpert(18,6)
  torch.manual_seed(seed+20000);self.router=nn.Sequential(nn.Linear(18,12),nn.Tanh(),nn.Linear(12,2))
 def components(self,x):
  with torch.no_grad():g=self.generalist(x)
  s=self.specialist(x);w=self.router(x[:,-1,:]).softmax(1);return torch.cat((g,s),dim=1),w
 def forward(self,x):
  e,w=self.components(x);return (e*w).sum(1,keepdim=True)
def create_big(seed):torch.manual_seed(seed);return TemporalExpert(18,10)
def counts():
 m=FullExperts(TemporalExpert(18,6),11);b=create_big(11);r={'generalist_total':sum(p.numel() for p in m.generalist.parameters()),'moe_total':sum(p.numel() for p in m.parameters()),'moe_trainable':sum(p.numel() for p in m.parameters() if p.requires_grad),'large_single_total':sum(p.numel() for p in b.parameters()),'large_single_trainable':sum(p.numel() for p in b.parameters() if p.requires_grad)};assert r=={'generalist_total':793,'moe_total':1840,'moe_trainable':1047,'large_single_total':1801,'large_single_trainable':1801},r;return r
