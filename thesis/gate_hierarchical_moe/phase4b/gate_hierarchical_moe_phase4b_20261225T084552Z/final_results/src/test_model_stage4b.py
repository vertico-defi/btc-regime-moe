import tempfile,unittest
from pathlib import Path
import numpy as np,torch
from cross_keys import Key
from gate_bridge import BSlice
from model_stage4b import fit_gate,forecast,sha
class ModelStage(unittest.TestCase):
 def test_fit_resume_forecast_and_corruption(self):
  torch.set_num_threads(1);torch.use_deterministic_algorithms(True);k=Key(1,42,43,'X1','N')
  def batch(day,rev=False):
   t=int(np.datetime64(day,'ms').astype('int64'))+np.arange(12,dtype=np.int64)*60000
   y=np.arange(12)%2.;z=np.zeros((12,4));z[:,0]=(1-2*y if rev else 2*y-1)
   return BSlice(t,np.ones((12,13)),z,y)
  train={'B_fit':batch('2022-08-03'),'B_validation':batch('2022-10-25',True),'C':batch('2022-11-03')}
  from types import SimpleNamespace
  c=train['C'];train['C']=SimpleNamespace(t=c.t,H=c.H,y=c.y,P=1/(1+np.exp(-c.z)))
  class E:pass
  e=E();e.t=np.arange(12,dtype=np.int64)*60000+1672531200000;e.H=np.ones((12,13));e.P=np.full((12,4),.5);e.b=np.full(12,.3)
  def cal(p,y,*,intercept,penalty):return {'slope':1.,'intercept':0.}
  with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:
   root=Path(a).resolve();other=Path(b).resolve()
   def stop(x):
    if x['epoch']==2:raise InterruptedError()
   with self.assertRaises(InterruptedError):fit_gate(root,k,train,'1'*64,'2'*64,lambda:True,stop)
   x=fit_gate(root,k,train,'1'*64,'2'*64,lambda:True);y=fit_gate(other,k,train,'1'*64,'2'*64,lambda:True)
   self.assertEqual(x['history'],y['history']);self.assertEqual(x['best_loss'],y['best_loss'])
   with np.load(root/'models'/k.name/'selected.npz',allow_pickle=False) as one,np.load(other/'models'/k.name/'selected.npz',allow_pickle=False) as two:
    for key in one.files:np.testing.assert_array_equal(one[key],two[key])
   c=forecast(root,k,train,e,cal,{'upstream':'2'*64},lambda:True);self.assertEqual(c['status'],'pass');self.assertEqual(forecast(root,k,train,e,cal,{'upstream':'2'*64},lambda:True),c)
   (root/'models'/k.name/'selected.npz').write_bytes(b'corrupt')
   with self.assertRaises(ValueError):fit_gate(root,k,train,'1'*64,'2'*64,lambda:True)
if __name__=='__main__':unittest.main()
