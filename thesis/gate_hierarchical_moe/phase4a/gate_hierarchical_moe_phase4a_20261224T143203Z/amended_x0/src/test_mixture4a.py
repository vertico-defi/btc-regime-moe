import unittest
import numpy as np
import torch
from mixture4a import expert,gate,gate_loss,aggregate,seed_for
class Mixture4a(unittest.TestCase):
 def test_initial_pairing(self):
  gen=torch.Generator().manual_seed(7); x=torch.randn(11,25,generator=gen,dtype=torch.float64)
  for i in ('E1','E2','E3','E4'):
   base=expert(1,42,i,'X0'); a=base(x[:,:9])
   for c,n in [('X1',17),('X2',17),('X3',25)]:
    wide=expert(1,42,i,c)
    self.assertTrue(torch.equal(base[0].weight,wide[0].weight[:,:9])); self.assertTrue(torch.count_nonzero(wide[0].weight[:,9:])==0)
    torch.testing.assert_close(a,wide(x[:,:n]),rtol=0,atol=1e-15)
  for k in ('A','N'):
   for c,n in [('X0',5),('X1',13),('X2',21),('X3',21)]:
    self.assertTrue(torch.equal(gate(1,42,k,c)(x[:,:n]),torch.zeros((11,4),dtype=torch.float64)))
 def test_mixture_contract(self):
  p,j=aggregate(np.array([[.8,.6,.4,.2]]),np.array([[.5,.25,.15,.1]]),np.array([.4]))
  np.testing.assert_allclose(p,[.63],rtol=0,atol=1e-15)
  np.testing.assert_allclose(j,[[.252,.148,.6]],rtol=0,atol=1e-15)
 def test_extra_columns_trainable(self):
  net=expert(1,42,'E1','X3');x=torch.ones(5,25,dtype=torch.float64)
  net(x).sum().backward();self.assertGreater(float(net[0].weight.grad[:,9:].abs().sum()),0.)
 def test_loss(self):
  z=torch.tensor([[1.,-1.,.4,-.4]],dtype=torch.float64);a=torch.tensor([[.1,.2,.3,.4]],dtype=torch.float64);y=torch.tensor([[1.]],dtype=torch.float64)
  expected=-(torch.softmax(a,1)*torch.sigmoid(z)).sum().log()
  torch.testing.assert_close(gate_loss(a,z,y),expected)
