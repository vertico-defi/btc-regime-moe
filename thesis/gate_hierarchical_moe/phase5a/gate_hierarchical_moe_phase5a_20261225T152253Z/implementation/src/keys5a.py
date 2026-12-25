"""Registered Phase 5A keys and explicit inheritance rules."""
from dataclasses import dataclass
from itertools import product
FOLDS=(1,2,3);SEEDS=(42,43,44);CONDITIONS=('X1','X1H');ARMS=('A','N')
@dataclass(frozen=True,order=True)
class Key:
 fold:int;e:int;g:int;condition:str;arm:str
 def __post_init__(self):
  if self.fold not in FOLDS or self.e not in SEEDS or self.g not in SEEDS or self.condition not in CONDITIONS or self.arm not in ARMS:raise ValueError('unregistered Phase 5A key')
 @property
 def inherited(self):return self.condition=='X1'
 @property
 def year(self):return 2022+self.fold
 @property
 def upstream(self):return f'fold{self.fold}_seed{self.e}'
 @property
 def policy(self):return f'{self.condition}|{self.arm}|p20'
 @property
 def coord(self):return (SEEDS.index(self.e),SEEDS.index(self.g),CONDITIONS.index(self.condition),ARMS.index(self.arm))
 @property
 def name(self):return f'fold{self.fold}_e{self.e}_g{self.g}_{self.condition}_{self.arm}_p20'
 @property
 def source(self):
  if not self.inherited:raise ValueError('new X1H key has no inherited account')
  return '4a' if self.e==self.g else '4b'
KEYS=tuple(Key(*x) for x in product(FOLDS,SEEDS,SEEDS,CONDITIONS,ARMS))
