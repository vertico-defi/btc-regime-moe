import sys
sys.path.insert(0,'src')
import torch
from pilot import MoE

def test_persistence_expert_and_mixture_shape():
    model=MoE()
    x=torch.zeros(3,5)
    assert model(x).shape==(3,)
    assert torch.allclose(model.gate(x).softmax(1).sum(1),torch.ones(3))
