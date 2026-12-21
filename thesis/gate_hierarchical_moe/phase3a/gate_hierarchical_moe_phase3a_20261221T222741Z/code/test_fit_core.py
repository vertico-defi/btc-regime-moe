import tempfile,unittest
from pathlib import Path
import numpy as np,torch
from fit_core import fit
class FitCoreTest(unittest.TestCase):
 def fixture(self,kind):
  r=np.random.default_rng(42);n=38;y=r.integers(0,2,n).astype(float);x=r.normal(size=(n,9 if kind=='E1' else 5));z=r.normal(size=(n,4));return ((x[:30],y[:30]),(x[30:],y[30:])) if kind=='E1' else ((x[:30],y[:30],z[:30]),(x[30:],y[30:],z[30:]))
 def test_interrupted_expert_and_neural_gate(self):
  for name in ('E1','N'):
   tr,va=self.fixture(name)
   with tempfile.TemporaryDirectory() as d:
    a,aa=fit(1,42,name,tr,va,fingerprint='same',checkpoint_dir=Path(d)/'continuous',max_epochs=5,batch_size=8)
    with self.assertRaises(InterruptedError):fit(1,42,name,tr,va,fingerprint='same',checkpoint_dir=Path(d)/'resume',max_epochs=5,batch_size=8,interrupt_after=2)
    b,bb=fit(1,42,name,tr,va,fingerprint='same',checkpoint_dir=Path(d)/'resume',max_epochs=5,batch_size=8);self.assertEqual(aa,bb)
    for x,y in zip(a.parameters(),b.parameters()):self.assertTrue(torch.equal(x,y))
    with self.assertRaises(ValueError):fit(1,42,name,tr,va,fingerprint='other',checkpoint_dir=Path(d)/'resume',max_epochs=5,batch_size=8)
if __name__=='__main__':unittest.main()
