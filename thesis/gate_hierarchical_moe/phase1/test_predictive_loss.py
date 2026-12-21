import torch
from phase1_models import Gate,gate_loss
torch.manual_seed(42);c=torch.randn(11,3);p=torch.sigmoid(torch.randn(11,1));q=torch.sigmoid(torch.randn(11,1));up=torch.randint(0,2,(11,1)).float();b=torch.sigmoid(torch.randn(11,1));y=torch.randint(0,2,(11,1)).float();g=Gate('nonlinear');a=g(c);d=a*p+(1-a)*q
joint=torch.cat([b*d,b*(1-d),1-b],dim=1);cls=torch.where(y[:,0]==0,torch.tensor(2),torch.where(up[:,0]==1,torch.tensor(0),torch.tensor(1)));nll=-joint[torch.arange(11),cls].log().sum();bce=torch.nn.functional.binary_cross_entropy(b,y,reduction='sum')+torch.nn.functional.binary_cross_entropy(d[y.bool()],up[y.bool()],reduction='sum');assert torch.allclose(nll,bce,atol=1e-5)
nohit=-torch.log(joint[:,2]).mean();assert all(torch.count_nonzero(v)==0 for v in torch.autograd.grad(nohit,g.parameters()))
print('PASS joint loss decomposition; no-hit gate independence')
