"""Phase 4A wider architectures with paired Phase 3A initialization.

This module does not fit models or consume market data.
"""
import torch
from torch import nn
from mixture3a_reference import expert as original_expert, gate as original_gate
from mixture3a_reference import seed_for, gate_loss, aggregate

EXPERT_WIDTHS={'X0':9,'X1':17,'X2':17,'X3':25}
GATE_WIDTHS={'X0':5,'X1':13,'X2':21,'X3':21}

def _widen(first, width):
 if width<first.in_features:raise ValueError('cannot shrink historical initialization')
 # The constructor's random draws are isolated: only zero columns are retained.
 with torch.random.fork_rng(devices=[]):
  wide=nn.Linear(width,first.out_features,dtype=first.weight.dtype,device=first.weight.device)
 with torch.no_grad():
  wide.weight.zero_();wide.weight[:,:first.in_features].copy_(first.weight);wide.bias.copy_(first.bias)
 return wide

def expert(fold,seed,slot,condition):
 if condition not in EXPERT_WIDTHS:raise ValueError('unknown feature condition')
 net=original_expert(fold,seed,slot);net[0]=_widen(net[0],EXPERT_WIDTHS[condition]);return net

def gate(fold,seed,kind,condition):
 if condition not in GATE_WIDTHS:raise ValueError('unknown feature condition')
 net=original_gate(fold,seed,kind);net[0]=_widen(net[0],GATE_WIDTHS[condition]);return net
