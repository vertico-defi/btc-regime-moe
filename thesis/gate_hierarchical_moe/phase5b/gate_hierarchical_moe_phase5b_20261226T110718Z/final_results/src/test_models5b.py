"""Synthetic checks against the authenticated protocol and independent optimizer."""
import sys,types,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import models5b as m
ROOT=Path(__file__).resolve().parents[2]
def reference():
 text=(ROOT/'PROTOCOL.md').read_text();appendix=text.split('## Appendix A. Tested numerical reference',1)[1];source=appendix.split('```python\n',1)[1].split('```',1)[0];module=types.ModuleType('protocol_reference');exec(compile(source,'protocol_appendix','exec'),module.__dict__);return module
class Models(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.ref=reference();cls.rng=np.random.default_rng(815)
 def test_reference_signal_and_forecasts(self):
  X=self.rng.normal(size=(500,9));U=self.rng.normal(size=(500,8));L=self.rng.normal(size=(500,8));S=m.signals(X,U,L);np.testing.assert_array_equal(S,self.ref.signals(X,U,L));scale=np.arange(1,7)/2;gain=np.arange(6)/3;np.testing.assert_array_equal(m.forecasts(S,scale,gain),self.ref.forecasts(S,scale,gain))
 def test_head_matches_reference_and_neutral(self):
  for mode in ('mixed','zero','one_class','negative'):
   s=self.rng.normal(size=200);y=self.rng.integers(0,2,size=200).astype(float)
   if mode=='zero':s[:]=0
   if mode=='one_class':y[:]=1
   if mode=='negative':y=(s<0).astype(float)
   got=m.fit_head(s,y);scale,gain=self.ref.fit_head(s,y);self.assertEqual(got['scale'],scale);self.assertEqual(got['gain'],gain)
  self.assertEqual(m.fit_head(np.zeros(4),np.array([0,1,1,0]))['gain'],0.)
  self.assertTrue(np.array_equal(m.forecasts(np.zeros((7,6)),np.ones(6),np.arange(6)/3),np.full((7,6),.5)))
 def test_signal_boundaries(self):
  X=np.zeros((4,9));U=np.zeros((4,8));L=np.zeros((4,8));X[:,0]=[1,-1,0,1];U[:,1]=[1,-1,1,0];U[:,2]=[1,-1,1,1];U[:,6]=.5;X[:,3]=[.2,-.2,0,0];L[:,0]=[.4,-.4,.4,.4];L[:,5]=[-.2,.2,0,-.2];L[:,6]=[1,1,1,1];L[:,7]=[0,0,0,.01];s=m.signals(X,U,L)
  np.testing.assert_array_equal(s[:,0],[.5,-.5,0,0]);np.testing.assert_array_equal(s[:,1],[.2,-.2,0,0]);np.testing.assert_array_equal(s[:,5],[-.2,.2,0,0])
 def test_allocator_reference_and_scipy(self):
  from scipy.optimize import minimize
  for width in (4,6):
   F=self.rng.uniform(.15,.85,(80,width));y=self.rng.integers(0,2,80);got=m.fit_constant(F,y);ref=self.ref.fit_constant(F,y);np.testing.assert_allclose(got['weights'],ref,rtol=0,atol=1e-12)
   Q=np.where(y[:,None]==1,F,1-F);u=np.full(width,1/width);fn=lambda w:-np.log(Q@w).mean()+.0005*np.sum((w-u)**2);result=minimize(fn,u,bounds=[(0,1)]*width,constraints={'type':'eq','fun':lambda w:w.sum()-1},method='SLSQP',options={'ftol':1e-12,'maxiter':3000});self.assertTrue(result.success);self.assertLessEqual(got['objective'],result.fun+1e-9)
 def test_equal_and_neutral_policies(self):
  F=np.full((5,6),.5);S=np.zeros_like(F);w4=np.full(4,.25);w6=np.full(6,1/6);out=m.policies(S,F,w4,w6);self.assertEqual(out.shape,(5,12));self.assertTrue(np.array_equal(out,np.full((5,12),.5)));np.testing.assert_array_equal(out,self.ref.policies(S,F,w4,w6))
 def test_policy_reference(self):
  S=self.rng.normal(size=(40,6));S[np.abs(S)<.5]=0;F=self.rng.uniform(.1,.9,(40,6));w4=m.project(self.rng.normal(size=4));w6=m.project(self.rng.normal(size=6));np.testing.assert_array_equal(m.policies(S,F,w4,w6),self.ref.policies(S,F,w4,w6))
 def test_invalid_inputs(self):
  with self.assertRaises(ValueError):m.signals(np.zeros((1,8)),np.zeros((1,8)),np.zeros((1,8)))
  with self.assertRaises(ValueError):m.fit_constant(np.full((3,4),.5),np.array([0,2,1]))
if __name__=='__main__':unittest.main()
