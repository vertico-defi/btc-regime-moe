import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np,torch
import bank
from mixture import expert
class BankTest(unittest.TestCase):
 def test_no_fit_without_complete_design(self):
  with tempfile.TemporaryDirectory() as d:
   with patch.object(bank,'P',Path(d)):
    with self.assertRaises(RuntimeError):bank.fit_bank(1,42)
 def test_selected_model_hash_binding(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'selected.npz';model=expert(1,42,'E1');np.savez(p,**{k:v.detach().numpy() for k,v in model.state_dict().items()});meta={'selected_sha256':bank.sha(p)};loaded=bank._load_selected(p,meta,1,42,'E1')
   for a,b in zip(model.parameters(),loaded.parameters()):self.assertTrue(torch.equal(a,b))
   p.write_bytes(p.read_bytes()+b' ')
   with self.assertRaises(ValueError):bank._load_selected(p,meta,1,42,'E1')
if __name__=='__main__':unittest.main()
