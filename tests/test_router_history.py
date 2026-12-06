import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import torch
from temporal_moe_models import create
from router_history_cache import hidden
from router_history_train import Router

def test_frozen_real_experts_and_hidden_conditions():
 torch.manual_seed(11);m=create('temporal_moe').eval();w=torch.randn(4,32,18);r=w[:,-1:,:].expand(-1,32,-1)
 with torch.no_grad():
  g=hidden(m.g,w[:,:,:9]);x=hidden(m.x,w);gr=hidden(m.g,r[:,:,:9]);xr=hidden(m.x,r);assert not torch.equal(g,gr) and not torch.equal(x,xr);e=torch.cat((torch.zeros(4,1),m.g.head(g),m.x.head(x)),1);p=(m.router(w[:,-1,:]).softmax(1)*e).sum(1,keepdim=True);assert torch.equal(p,m(w));torch.manual_seed(23);a=Router();torch.manual_seed(23);b=Router();assert all(torch.equal(x,y) for x,y in zip(a.parameters(),b.parameters()));cur=w[:,-1,:];ah=torch.cat((cur,g,x),1);bh=torch.cat((cur,gr,xr),1);assert torch.equal(ah[:,:18],bh[:,:18]);assert torch.equal(e,torch.cat((torch.zeros(4,1),m.g(w[:,:,:9]),m.x(w)),1));assert a(ah,e).shape==b(bh,e).shape==(4,)
