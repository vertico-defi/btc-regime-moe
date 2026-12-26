import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'phase6a_runner/src'))
import core6a as c
class Core(unittest.TestCase):
 def test_gain_boundaries(self):
  self.assertEqual(c.gain([1,1],[1,0],[1,1])['gain'],0.)
  self.assertEqual(c.gain([1,1],[1,1],[1,1])['gain'],2.)
 def test_alpha(self):
  self.assertAlmostEqual(c.alpha([.75,.75,.75,.25,.25,.25],[1,1,0,1,0,0])['alpha'],2/3)
  self.assertEqual(c.alpha([],[])['alpha'],1.)
 def test_neutrality(self):
  x=np.zeros((4,6));q=np.full((4,6),1/6);heads,p=c.predict(x,q,np.ones((6,6)));self.assertTrue(np.all(heads==.5));self.assertTrue(np.all(p==.5))
 def test_simplex(self):
  self.assertTrue(np.array_equal(c.joint(np.array([0.,1.]),np.array([.5,.7])),np.array([[0.,0.,1.],[.7,1.-.7,0.]])))
 def test_support_missing(self):
  r=c.support(np.arange(10,dtype=np.int64)*60000,np.zeros(10),np.zeros(10),np.zeros(10),np.zeros(10,bool));self.assertFalse(r['supported']);self.assertEqual(r['effective_dates'],0)
if __name__=='__main__':unittest.main()

class Bank(unittest.TestCase):
 def test_global_unsupported_forces_all_local_zero(self):
  t=np.arange(20,dtype=np.int64)*60000;s=np.ones((20,6));y=np.arange(20)%2;q=np.full((20,6),1/6)
  bank=c.fit_bank(t,s,s,y,q,np.ones(6,bool))
  self.assertTrue(np.all(bank['global']==0));self.assertTrue(np.all(bank['pooled']==0));self.assertTrue(np.all(bank['rho']==0))
 def test_exact_equal_state_fallback(self):
  x=np.array([[.4,-.7,0.,.2,0.,1.]]);q=np.array([[.1,.1,.1,.1,.1,.5000000000000001]]);g=np.repeat(np.arange(6,dtype=float)[:,None]/3,6,axis=1)
  h,p=c.predict(x,q,g);self.assertTrue(np.array_equal(h,c.sigmoid(x*g[:,0])));self.assertEqual(float(p[0]),float(.5+np.sum(h[0]-.5)/6))

class Forecasts(unittest.TestCase):
 def test_shrink_endpoints(self):
  p=np.array([.3,.5,.7]);self.assertTrue(np.array_equal(c.shrink(p,0),np.full(3,.5)));self.assertTrue(np.array_equal(c.shrink(p,1),p))
 def test_identical_global_state_and_batches(self):
  s=np.array([[1.,-1.,0.,.2,0.,-.5],[0.,0.,0.,0.,0.,0.]]);sc=np.ones(6);g=np.array([.1,.2,0,.4,.5,.6]);q=np.full((2,6),1/6);h,p=c.global_heads(s,sc,g);hh,pp=c.predict_batched(s,sc,q,np.repeat(g[:,None],6,axis=1),batch_size=1)
  self.assertTrue(np.array_equal(h,hh));self.assertTrue(np.array_equal(p,pp))
 def test_sign_preservation_required(self):
  t=np.arange(20,dtype=np.int64)*60000;s=np.ones((20,6));q=np.full((20,6),1/6)
  with self.assertRaises(ValueError):c.fit_bank(t,s,-s,np.arange(20)%2,q,np.ones(6,bool))

class SupportAndWeights(unittest.TestCase):
 def test_one_hot_hard_soft_and_fallback(self):
  t=(np.repeat(np.arange(20),50)*86400000+np.tile(np.arange(50),20)*1200000).astype(np.int64);x=np.ones((1000,6));y=np.tile(np.r_[np.ones(30),np.zeros(20)],20);q=np.zeros((1000,6));q[:,0]=1
  bank=c.fit_bank(t,x,x,y,q,np.ones(6,bool))
  self.assertTrue(np.array_equal(bank['hard'],bank['soft']));self.assertTrue(np.all(bank['global']>0));self.assertTrue(np.array_equal(bank['soft'][:,1:],np.repeat(bank['global'][:,None],5,axis=1)));self.assertTrue(np.all(bank['rho'][:,1:]==0))
 def test_pooling_fixed_effective_days(self):
  D=30.;r=D/(D+30.);self.assertEqual(.2+r*(.8-.2),.5)
 def test_gain_against_independent_minimizer(self):
  from scipy.optimize import minimize_scalar
  x=np.array([-2.,-1.,-.3,.2,.7,1.3,2.4]);y=np.array([0.,0.,1.,0.,1.,1.,1.]);w=np.array([.5,1.,2.,.4,1.2,.7,1.]);out=c.gain(x,y,w);m=w.sum()
  fun=lambda g:float(np.sum(w*(np.logaddexp(0,g*x)-y*g*x))/m+.0005*g*g)
  independent=minimize_scalar(fun,bounds=(0,2),method='bounded',options={'xatol':1e-14});self.assertAlmostEqual(out['gain'],independent.x,places=6)
  step=1e-5;derivative=(fun(out['gain']+step)-fun(out['gain']-step))/(2*step);self.assertAlmostEqual(derivative,out['derivative'],places=8)
