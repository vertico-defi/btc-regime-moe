import sys
sys.path.insert(0,'src')
import torch
from masked_moe import MaskedMoE

def test_stale_invariance():
 torch.manual_seed(4);m=MaskedMoE().eval();x=torch.randn(128,17);x[:,16]=1;y=x.clone();y[:,8:16]+=torch.randn_like(y[:,8:16])*100
 with torch.no_grad():a=m(x);b=m(y)
 assert torch.equal(a,b)
 x[:,16]=0;y=x.clone();y[:,8:16]+=10
 with torch.no_grad():assert not torch.equal(m(x),m(y))
if __name__=='__main__':test_stale_invariance();print('stale OKX perturbation invariance passed')
