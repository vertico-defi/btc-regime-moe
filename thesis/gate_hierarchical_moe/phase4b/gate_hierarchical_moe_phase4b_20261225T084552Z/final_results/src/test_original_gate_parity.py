"""Synthetic numerical parity against authenticated original gate implementation."""
import hashlib,json,sys,unittest
from pathlib import Path
import numpy as np
import torch
from cross_keys import Key
import gate_bridge
ROOT=Path(__file__).resolve().parents[2]
P=ROOT.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z'
SRC=P/'phase4a_runner/src'
MANIFEST_HASH='ae927d873d9480b73234b341ecb923d7de882c0339a5ec21367b12e2516d08d5'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class OriginalGateParity(unittest.TestCase):
 def test_initialization_and_loss_gradient(self):
  m=P/'CODE_MANIFEST.json';self.assertEqual(sha(m),MANIFEST_HASH);manifest=json.loads(m.read_text())
  for name in ('mixture4a.py','mixture3a_reference.py'):
   self.assertEqual(sha(SRC/name),manifest['src/'+name])
  sys.path.insert(0,str(SRC))
  try:
   import mixture4a
   torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
   rng=np.random.default_rng(42)
   for fold in (1,2,3):
    for seed in (42,43,44):
     for cond in ('X1','X2'):
      for arm in ('A','N'):
       k=Key(fold,42,seed,cond,arm);a=gate_bridge.initial_gate(k);b=mixture4a.gate(fold,seed,arm,cond)
       for n,w in a.state_dict().items():self.assertTrue(torch.equal(w,b.state_dict()[n]),(k,n))
       h=torch.from_numpy(rng.normal(size=(11,13 if cond=='X1' else 21)))
       y=torch.from_numpy((np.arange(11)%2.).reshape(-1,1));z=torch.from_numpy(rng.normal(size=(11,4)))
       la=gate_bridge._loss(a,h,y,z);lb=mixture4a.gate_loss(b(h),z,y)
       self.assertTrue(torch.equal(la,lb),k);la.backward();lb.backward()
       for x,v in zip(a.parameters(),b.parameters()):self.assertTrue(torch.equal(x.grad,v.grad),k)
  finally:sys.path.remove(str(SRC))
