import tempfile,unittest
from pathlib import Path
import numpy as np
import torch
from gates import fit_gate
class GateTest(unittest.TestCase):
 def data(self):
  rng=np.random.default_rng(42);h=rng.normal(size=(40,5));pt=1/(1+np.exp(-h[:,0]));pm=np.full(40,.5);y=(rng.random(40)<pt).astype(float);return (h[:30],pt[:30],pm[:30],y[:30]),(h[30:],pt[30:],pm[30:],y[30:])
 def test_identical_paired_neutral(self):
  a,b=self.data();m,x=fit_gate(a,b,'neural',42,max_epochs=5);n,y=fit_gate(a,b,'neural',42,max_epochs=5);self.assertEqual(x,y)
  for p,q in zip(m.parameters(),n.parameters()):self.assertTrue(torch.equal(p,q))
 def test_interruption_resume(self):
  a,b=self.data();ref,x=fit_gate(a,b,'affine',43,max_epochs=6,batch_size=8)
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'state.pt'
   with self.assertRaises(InterruptedError):fit_gate(a,b,'affine',43,max_epochs=6,batch_size=8,checkpoint=p,fingerprint='fixture',interrupt_after=2)
   res,y=fit_gate(a,b,'affine',43,max_epochs=6,batch_size=8,checkpoint=p,fingerprint='fixture');self.assertEqual(x,y)
   for aa,bb in zip(ref.parameters(),res.parameters()):self.assertTrue(torch.equal(aa,bb))
   with self.assertRaises(ValueError):fit_gate(a,b,'affine',43,max_epochs=6,batch_size=8,checkpoint=p,fingerprint='different')
if __name__=='__main__':unittest.main()
