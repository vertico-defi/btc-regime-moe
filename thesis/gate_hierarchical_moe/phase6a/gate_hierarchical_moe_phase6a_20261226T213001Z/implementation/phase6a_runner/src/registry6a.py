"""Frozen Phase 6A production account identifiers."""
from dataclasses import dataclass
from itertools import product
POLICIES=('G','GC','H','S','P')
FOLDS=(1,2,3)
SEEDS=(42,43,44)
@dataclass(frozen=True,order=True)
class Key:
 fold:int
 seed:int
 policy:str
 def __post_init__(self):
  if self.fold not in FOLDS or self.seed not in SEEDS or self.policy not in POLICIES:raise ValueError('unregistered Phase 6A account')
 @property
 def year(self):return 2022+self.fold
 @property
 def name(self):return f'fold{self.fold}_e{self.seed}_{self.policy}_p20'
 @property
 def inherited(self):return False
KEYS=tuple(Key(*x) for x in product(FOLDS,SEEDS,POLICIES))
if len(KEYS)!=45 or len({k.name for k in KEYS})!=45:raise RuntimeError('invalid Phase 6A inventory')
