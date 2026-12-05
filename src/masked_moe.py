"""MoE that cannot use stale OKX features in either router or experts."""
import torch
from study import MoE

class MaskedMoE(MoE):
 def __init__(self):super().__init__(17,8,True)
 def forward(self,x):
  stale=x[:,16:17]>.5
  # Removing stale OKX inputs precedes both expert and router computations.
  clean=torch.cat((x[:,:8],torch.where(stale,torch.zeros_like(x[:,8:16]),x[:,8:16]),x[:,16:17]),dim=1)
  gate=self.g(clean[:,:8]);cross=self.x(clean);experts=torch.cat((torch.zeros_like(gate),gate,cross),dim=1);logits=self.router(clean);logits=torch.cat((logits[:,:2],logits[:,2:3].masked_fill(stale,float('-inf'))),dim=1)
  return (experts*logits.softmax(1)).sum(1)
