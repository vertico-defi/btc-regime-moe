import sys
sys.path.insert(0,'src')
import numpy as np,torch
from opportunity_train import model,brier

def test_probability_outputs_and_scores():
 x=torch.randn(32,16)
 for name in ['volatility','nonlinear','moe']:
  m=model(name);p=m(x).exp().detach().numpy();assert p.shape==(32,3);np.testing.assert_allclose(p.sum(1),1,atol=1e-6)
 assert brier(np.eye(3),np.arange(3))==0
if __name__=='__main__':test_probability_outputs_and_scores();print('three-way probability normalization and Brier tests passed')
