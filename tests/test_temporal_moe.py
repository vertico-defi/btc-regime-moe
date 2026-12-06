import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import torch
from temporal_moe_models import create,counts

def test_counts_and_shape():
 assert counts()=={'original':517,'matched_latest':908,'temporal_moe':908,'single_temporal':793}
 for name in counts():assert create(name)(torch.zeros(2,32,18)).shape==(2,1)

def test_latest_models_ignore_history():
 for name in ('original','matched_latest'):
  m=create(name).eval();x=torch.randn(2,32,18);y=x.clone();y[:,:-1,:]=torch.randn_like(y[:,:-1,:]);assert torch.equal(m(x),m(y))

def test_temporal_uses_oldest_and_gate_ignores_okx():
 torch.manual_seed(7);m=create('temporal_moe').eval();x=torch.randn(2,32,18);y=x.clone();y[:,0,:]+=10
 with torch.no_grad():assert not torch.equal(m(x),m(y))
 a=x.clone();a[:,:,9:]+=100
 with torch.no_grad():assert torch.equal(m.g(x[:,:,:9]),m.g(a[:,:,:9]))
