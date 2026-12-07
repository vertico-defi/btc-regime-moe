import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import torch
from full_experts_models import FullExperts,counts
from temporal_moe_models import TemporalExpert

def test_frozen_generalist_and_mixture():
 assert counts()['moe_total']==1840
 torch.manual_seed(11);g=TemporalExpert(18,6);m=FullExperts(g,11);x=torch.randn(4,32,18);e,w=m.components(x);assert torch.equal(m(x),(e*w).sum(1,keepdim=True));m(x).abs().mean().backward();assert all(p.grad is None for p in m.generalist.parameters());assert all(p.grad is not None for p in m.specialist.parameters());assert all(p.grad is not None for p in m.router.parameters())
