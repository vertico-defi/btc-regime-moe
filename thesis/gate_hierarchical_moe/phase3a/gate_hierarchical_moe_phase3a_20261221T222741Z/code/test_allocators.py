import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np,torch
import allocators,bank
from mixture import gate
class AllocatorTest(unittest.TestCase):
 def test_no_fit_without_design(self):
  with tempfile.TemporaryDirectory() as d:
   with patch.object(bank,'P',Path(d)):
    with self.assertRaises(RuntimeError):allocators.fit_allocators(1,42)
 def test_selected_hash_binding(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'selected.npz';model=gate(1,42,'N');np.savez(p,**{k:v.detach().numpy() for k,v in model.state_dict().items()});meta={'selected_sha256':allocators.sha(p)};loaded=allocators._selected(p,meta,1,42,'N')
   for a,b in zip(model.parameters(),loaded.parameters()):self.assertTrue(torch.equal(a,b))
   p.write_bytes(p.read_bytes()+b' ')
   with self.assertRaises(ValueError):allocators._selected(p,meta,1,42,'N')
if __name__=='__main__':unittest.main()
