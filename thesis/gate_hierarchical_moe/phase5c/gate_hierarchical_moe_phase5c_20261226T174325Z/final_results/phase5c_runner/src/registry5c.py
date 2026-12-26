"""Frozen Phase 5C annual key registry."""
from dataclasses import dataclass
@dataclass(frozen=True,order=True)
class Key:
 fold:int;seed:int;policy:str
 def __post_init__(self):
  if self.fold not in (1,2,3) or self.seed not in (42,43,44) or self.policy not in ('E1','K6N','K6'):raise ValueError('unregistered annual key')
 @property
 def year(self):return 2022+self.fold
 @property
 def inherited(self):return self.policy in ('E1','K6')
 @property
 def name(self):return f'fold{self.fold}_e{self.seed}_{self.policy}_p20'
