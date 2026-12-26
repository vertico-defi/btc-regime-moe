"""Frozen Phase 5B canonical policy and task identities."""
from dataclasses import dataclass
from itertools import product
from models5b import POLICIES
FOLDS=(1,2,3);SEEDS=(42,43,44);NEW=POLICIES[:12];INHERITED=POLICIES[12:]
@dataclass(frozen=True,order=True)
class Key:
 fold:int;seed:int;policy:str
 def __post_init__(self):
  if self.fold not in FOLDS or self.seed not in SEEDS or self.policy not in POLICIES:raise ValueError('unregistered annual key')
 @property
 def name(self):return f'fold{self.fold}_e{self.seed}_{self.policy}_p20'
 @property
 def inherited(self):return self.policy in INHERITED
 @property
 def year(self):return 2022+self.fold
 @property
 def coord(self):return FOLDS.index(self.fold),SEEDS.index(self.seed),POLICIES.index(self.policy)
KEYS=tuple(Key(*v) for v in product(FOLDS,SEEDS,POLICIES))
if len(KEYS)!=126 or sum(k.inherited for k in KEYS)!=18 or len(set(KEYS))!=126:raise RuntimeError('invalid registered inventory')
