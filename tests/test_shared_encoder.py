import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import torch
from shared_encoder_models import create,counts

def test_counts_initialization_and_head_mixture():
 assert counts()=={'single_head':851,'two_heads':850}
 torch.manual_seed(11);a=create('single_head');torch.manual_seed(11);b=create('two_heads');assert all(torch.equal(x,y) for x,y in zip(a.encoder.parameters(),b.encoder.parameters()))
 x=torch.randn(4,32,18);h,w=b.components(x);assert torch.allclose(w.sum(1),torch.ones(4));assert torch.equal(b(x),(h*w).sum(1,keepdim=True));assert a(x).shape==(4,1)
