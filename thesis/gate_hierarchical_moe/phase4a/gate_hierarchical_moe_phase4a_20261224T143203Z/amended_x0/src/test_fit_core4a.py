import tempfile,unittest
from pathlib import Path
import numpy as np
import torch
from inputs4a import ROOT
from fit_core4a import fit
class FitRecovery(unittest.TestCase):
 def test_expert_interruption(self):
  rng=np.random.default_rng(42);x=rng.normal(size=(24,17));y=np.array([0.,1.]*12)
  with tempfile.TemporaryDirectory(dir=ROOT/'tmp',prefix='synthetic-fit-') as name:
   p=Path(name);args=(1,42,'E1',(x[:16],y[:16]),(x[16:],y[16:]))
   kw=dict(condition='X1',fingerprint='synthetic-only',max_epochs=3,patience=20,batch_size=8)
   full,full_meta=fit(*args,checkpoint_dir=p/'full',**kw)
   with self.assertRaises(InterruptedError):fit(*args,checkpoint_dir=p/'restart',interrupt_after=1,**kw)
   resumed,resumed_meta=fit(*args,checkpoint_dir=p/'restart',**kw)
   for k,v in full.state_dict().items():self.assertTrue(torch.equal(v,resumed.state_dict()[k]))
   self.assertEqual(full_meta,resumed_meta)
 def test_gate_interruption(self):
  rng=np.random.default_rng(29);x=rng.normal(size=(24,21));y=np.array([0.,1.]*12);z=rng.normal(size=(24,4))
  with tempfile.TemporaryDirectory(dir=ROOT/'tmp',prefix='synthetic-gate-') as name:
   p=Path(name);args=(1,42,'N',(x[:16],y[:16],z[:16]),(x[16:],y[16:],z[16:]))
   kw=dict(condition='X2',fingerprint='synthetic-only',max_epochs=3,patience=20,batch_size=8)
   full,full_meta=fit(*args,checkpoint_dir=p/'full',**kw)
   with self.assertRaises(InterruptedError):fit(*args,checkpoint_dir=p/'restart',interrupt_after=1,**kw)
   resumed,resumed_meta=fit(*args,checkpoint_dir=p/'restart',**kw)
   for k,v in full.state_dict().items():self.assertTrue(torch.equal(v,resumed.state_dict()[k]))
   self.assertEqual(full_meta,resumed_meta)
