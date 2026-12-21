import unittest
import numpy as np,torch
from mixture import seed_for,expert,gate,aggregate,gate_loss,vote_groups
class MixtureTest(unittest.TestCase):
 def test_required_example(self):
  p,q=aggregate([[.8,.6,.4,.2]],[[.5,.25,.15,.1]],[.4]);np.testing.assert_allclose(p,[.63]);np.testing.assert_allclose(q,[[.252,.148,.6]])
 def test_permutation_and_zero(self):
  x=np.array([[.9,.7,.2,.1]]);w=np.array([[.1,.2,.3,.4]]);p,q=aggregate(x,w,[0]);j=[2,0,3,1];p2,q2=aggregate(x[:,j],w[:,j],[0]);np.testing.assert_allclose(p,p2);np.testing.assert_array_equal(q,[[0,0,1]]);np.testing.assert_array_equal(q,q2)
 def test_identical_and_invalid(self):
  p,_=aggregate([[.7]*4],[[.1,.2,.3,.4]],[.5]);np.testing.assert_allclose(p,[.7])
  with self.assertRaises(ValueError):aggregate([[.7]*4],[[.1]*4],[.5])
  with self.assertRaises(ValueError):aggregate([[.7]*4],[[.25]*4],[np.nan])
 def test_parameter_counts_and_initialization(self):
  self.assertEqual(sum(p.numel() for p in expert(1,42,'E1').parameters()),89);self.assertEqual(sum(p.numel() for p in expert(1,42,'S').parameters()),441);self.assertEqual(sum(p.numel() for p in gate(1,42,'A').parameters()),24);self.assertEqual(sum(p.numel() for p in gate(1,42,'N').parameters()),84)
  for name in ('A','N'):np.testing.assert_allclose(torch.softmax(gate(1,42,name)(torch.zeros((2,5),dtype=torch.float64)),dim=1).detach().numpy(),np.full((2,4),.25))
 def test_gradient_and_frozen_experts(self):
  g=gate(1,42,'N');h=torch.tensor([[1.,2.,3.,1.,0.],[2.,1.,.5,0.,1.]],dtype=torch.float64);expert_logits=torch.tensor([[2.,1.,-1.,-2.],[-1.,2.,1.,-2.]],dtype=torch.float64,requires_grad=True);y=torch.tensor([[1.],[0.]],dtype=torch.float64);opt=torch.optim.Adam(g.parameters(),lr=.001);loss=gate_loss(g(h),expert_logits,y);loss.backward();self.assertIsNone(expert_logits.grad);self.assertEqual(float(torch.max(torch.abs(g[0].weight.grad))),0.);self.assertGreater(float(torch.max(torch.abs(g[-1].weight.grad))),0.);opt.step();opt.zero_grad();gate_loss(g(h),expert_logits,y).backward();self.assertGreater(float(torch.max(torch.abs(g[0].weight.grad))),0.)
 def test_vote_groups_and_ties(self):
  g,t=vote_groups([[.5,.7,.2,.9],[.1,.2,.3,.4]]);np.testing.assert_array_equal(g,[2,0]);np.testing.assert_array_equal(t,[1,0])
 def test_seed_reproducibility(self):
  self.assertEqual(seed_for(1,42,'AN','order',1),seed_for(1,42,'AN','order',1));self.assertNotEqual(seed_for(1,42,'E1','init',0),seed_for(1,42,'E2','init',0))
if __name__=='__main__':unittest.main()
