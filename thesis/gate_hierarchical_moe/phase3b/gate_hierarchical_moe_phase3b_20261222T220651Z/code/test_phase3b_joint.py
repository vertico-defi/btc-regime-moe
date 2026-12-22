import tempfile,unittest
from pathlib import Path
import numpy as np,torch
from mixture import expert
from phase3b_joint import System,fit
from phase3b_registry import PARAMETERS,TASKS
class JointTest(unittest.TestCase):
 def setUp(self):
  torch.set_num_threads(1);r=np.random.default_rng(42);self.x=r.normal(size=(24,9));self.h=r.normal(size=(24,5));self.y=r.integers(0,2,24).astype(float);self.states={n:{k:v.detach().clone() for k,v in expert(1,42,n).state_dict().items()} for n in ('E1','E2','E3','E4','S')}
 def batch(self):return tuple(torch.from_numpy(a) for a in (self.x,self.h,self.y))
 def test_counts_uniform_identity_and_frozen_storage(self):
  models={a:System(1,42,a,self.states) for a in TASKS}
  for arm,m in models.items():self.assertEqual(sum(p.numel() for p in m.parameters() if p.requires_grad),PARAMETERS[arm])
  xx,hh,_=self.batch();v=[models[a].probability(xx,hh).detach().numpy() for a in ('Af','Nf','Fj','Aj','Nj')]
  for z in v[1:]:np.testing.assert_array_equal(v[0],z)
  self.assertNotEqual(models['Fj'].bank[0][0].weight.data_ptr(),models['Aj'].bank[0][0].weight.data_ptr())
  self.assertAlmostEqual(float(np.dot([.8,.6,.4,.2],[.5,.25,.15,.1])),.63,places=15)
 def test_joint_gradients_and_frozen_gate_identity(self):
  models={a:System(1,42,a,self.states) for a in ('Af','Nf','Fj','Aj','Nj')};batch=self.batch()
  for m in models.values():m.loss(*batch).backward()
  for key in ('Aj','Nj'):
   for p,q in zip(models['Fj'].bank.parameters(),models[key].bank.parameters()):torch.testing.assert_close(p.grad,q.grad,rtol=0,atol=1e-15)
  for f,j in (('Af','Aj'),('Nf','Nj')):
   for p,q in zip(models[f].router.parameters(),models[j].router.parameters()):torch.testing.assert_close(p.grad,q.grad,rtol=0,atol=1e-15)
   self.assertTrue(all(p.grad is None for p in models[f].bank.parameters()))
  self.assertTrue(all(torch.linalg.vector_norm(p.grad)>0 for p in models['Nj'].bank.parameters()))
  self.assertEqual(float(torch.linalg.vector_norm(models['Nj'].router[0].weight.grad)),0.)
  opt=torch.optim.Adam([p for p in models['Nj'].parameters() if p.requires_grad],lr=.001);opt.step();opt.zero_grad();models['Nj'].loss(*batch).backward();self.assertGreater(float(torch.linalg.vector_norm(models['Nj'].router[0].weight.grad)),0.)
 def test_epoch_zero_remains_selected_and_joint_gradient_finite_difference(self):
  m=System(1,42,'Nj',self.states);x,h,y=self.batch();m.loss(x,h,y).backward();param=m.bank[0][0].weight;analytic=float(param.grad[0,0]);eps=1e-6
  with torch.no_grad():
   original=param[0,0].item();param[0,0]=original+eps;plus=float(m.loss(x,h,y));param[0,0]=original-eps;minus=float(m.loss(x,h,y));param[0,0]=original
  self.assertAlmostEqual(analytic,(plus-minus)/(2*eps),places=7)
  with tempfile.TemporaryDirectory() as d:
   data=(self.x,self.h,self.y);kwargs=dict(fingerprint='zero-wins',max_epochs=4,patience=2,min_improvement=10.,batch_size=7);a,ar=fit(1,42,'Nj',self.states,data,data,checkpoint_dir=Path(d)/'a',**kwargs)
   with self.assertRaises(InterruptedError):fit(1,42,'Nj',self.states,data,data,checkpoint_dir=Path(d)/'b',interrupt_after=1,**kwargs)
   b,br=fit(1,42,'Nj',self.states,data,data,checkpoint_dir=Path(d)/'b',**kwargs);self.assertEqual(ar,br);self.assertEqual(ar['best_epoch'],0);self.assertEqual(ar['final_epoch'],2)
   initial=System(1,42,'Nj',self.states)
   for k,v in a.state_dict().items():self.assertTrue(torch.equal(v,initial.state_dict()[k]) and torch.equal(v,b.state_dict()[k]),k)
 def test_recovery_at_zero_and_later(self):
  for arm in ('Nf','Nj'):
   for stop in (0,2):
    with self.subTest(arm=arm,stop=stop),tempfile.TemporaryDirectory() as d:
     kw=dict(fingerprint='fixture',max_epochs=4,batch_size=7,patience=20);train=(self.x[:18],self.h[:18],self.y[:18]);val=(self.x[18:],self.h[18:],self.y[18:]);a,ar=fit(1,42,arm,self.states,train,val,checkpoint_dir=Path(d)/'a',**kw)
     with self.assertRaises(InterruptedError):fit(1,42,arm,self.states,train,val,checkpoint_dir=Path(d)/'b',interrupt_after=stop,**kw)
     b,br=fit(1,42,arm,self.states,train,val,checkpoint_dir=Path(d)/'b',**kw);self.assertEqual(ar,br)
     for key,t in a.state_dict().items():self.assertTrue(torch.equal(t,b.state_dict()[key]),key)
if __name__=='__main__':unittest.main()
