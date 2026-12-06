"""Prespecified 32-row causal temporal and parameter-matched reference models."""
import torch
from torch import nn
from torch.nn import functional as F
from neural_experts import model as original_model
DILATIONS=(1,2,4,8,16)
class TemporalExpert(nn.Module):
 def __init__(self,n,width):
  super().__init__();self.convs=nn.ModuleList([nn.Conv1d(n,width,3)]+[nn.Conv1d(width,width,3,dilation=d) for d in DILATIONS[1:]]);self.head=nn.Linear(width,1)
 def forward(self,x):
  z=x.transpose(1,2)
  for conv,dilation in zip(self.convs,DILATIONS):z=torch.tanh(conv(F.pad(z,(2*dilation,0))))
  return self.head(z[:,:,-1])
class TemporalMoE(nn.Module):
 def __init__(self):
  super().__init__();self.g=TemporalExpert(9,3);self.x=TemporalExpert(18,4);self.router=nn.Sequential(nn.Linear(18,12),nn.Tanh(),nn.Linear(12,3))
 def forward(self,x):
  e=torch.cat((torch.zeros_like(x[:,-1,:1]),self.g(x[:,:,:9]),self.x(x)),dim=1);return (e*self.router(x[:,-1,:]).softmax(1)).sum(1,keepdim=True)
class LatestMoE(nn.Module):
 def __init__(self):
  super().__init__();self.g=nn.Sequential(nn.Linear(9,9),nn.Tanh(),nn.Linear(9,1));self.x=nn.Sequential(nn.Linear(18,27),nn.Tanh(),nn.Linear(27,1));self.router=nn.Sequential(nn.Linear(18,12),nn.Tanh(),nn.Linear(12,3))
 def forward(self,x):
  z=x[:,-1,:];e=torch.cat((torch.zeros_like(z[:,:1]),self.g(z[:,:9]),self.x(z)),dim=1);return (e*self.router(z).softmax(1)).sum(1,keepdim=True)
class LatestOriginal(nn.Module):
 def __init__(self):super().__init__();self.net=original_model('two')
 def forward(self,x):return self.net(x[:,-1,:])
def create(name):
 return {'temporal_moe':TemporalMoE,'matched_latest':LatestMoE,'original':LatestOriginal,'single_temporal':lambda:TemporalExpert(18,6)}[name]()
def counts():
 actual={k:sum(p.numel() for p in create(k).parameters()) for k in ('original','matched_latest','temporal_moe','single_temporal')};expected={'original':517,'matched_latest':908,'temporal_moe':908,'single_temporal':793};assert actual==expected,(actual,expected);return actual
