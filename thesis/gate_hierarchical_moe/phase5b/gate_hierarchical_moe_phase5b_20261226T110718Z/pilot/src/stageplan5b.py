"""Canonical, serialized Phase 5B workflow and strict dispatch contract.

Every receipt is checked again by the provider before a unit can be reused.
Fixture runs use this same plan, omitting only the rehearsal that invokes them.
"""
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
import re
from registry5b import FOLDS,SEEDS,NEW,KEYS,Key

@dataclass(frozen=True)
class Step:
 op:str
 fold:int|None=None
 seed:int|None=None
 item:str|None=None
 @property
 def name(self):
  parts=[self.op]
  if self.fold is not None:parts.append(f'fold{self.fold}')
  if self.seed is not None:parts.append(f'e{self.seed}')
  if self.item is not None:parts.append(self.item)
  return '/'.join(parts)
 @property
 def key(self):
  if self.op not in ('inherit','annual','score'):return None
  return Key(self.fold,self.seed,self.item)

def _fold_fits(fold):
 for expert in range(1,7):yield Step('expert',fold=fold,item=f'E{expert}')
 yield Step('bc_forecasts',fold=fold)
 for width in (4,6):yield Step('allocation',fold=fold,item=f'K{width}')
 yield Step('select',fold=fold)
 for window in ('short','broad'):yield Step('rank',fold=fold,item=window)
 for policy in NEW:yield Step('calibration',fold=fold,item=policy)

def stages():
 yield Step('authenticate')
 for k in KEYS:
  if k.inherited:yield Step('inherit',k.fold,k.seed,k.policy)
 for op in ('control','tests','rehearsal','freeze','queue_implementation'):yield Step(op)
 yield from _fold_fits(1)
 yield Step('forecast',fold=1,seed=42)
 for op in ('pilot','recovery','config','queue_pilot'):yield Step(op)
 for fold in FOLDS:
  if fold!=1:yield from _fold_fits(fold)
  for seed in SEEDS:
   if (fold,seed)!=(1,42):yield Step('forecast',fold=fold,seed=seed)
   for policy in NEW:yield Step('annual',fold,seed,policy)
 yield Step('verify_all_annual')
 for k in KEYS:yield Step('score',k.fold,k.seed,k.policy)
 for op in ('canonical','diagnostics','analysis','report','science','archive','verify_archive','queue_final_results','verify_publication','verify_final'):yield Step(op)

PLAN=tuple(stages());OPS=frozenset(s.op for s in PLAN)
if len({s.name for s in PLAN})!=len(PLAN):raise RuntimeError('stage identity collision')
for op,count in {'expert':18,'bc_forecasts':3,'allocation':6,'select':3,'rank':6,'calibration':36,'forecast':9,'inherit':18,'annual':108,'score':126}.items():
 if sum(s.op==op for s in PLAN)!=count:raise RuntimeError('invalid registered inventory: '+op)

def _execute(plan,ops,handlers,check,guard,event):
 if set(handlers)!=ops or not all(callable(v) for v in handlers.values()) or not all(callable(v) for v in (check,guard,event)):raise ValueError('all registered stage callbacks and verifiers are required')
 completed={};prior=MappingProxyType(completed)
 for step in plan:
  if guard() is not True:raise RuntimeError('resource guard lost')
  digest=check(step,prior)
  if digest is None:
   event(step,'starting');handlers[step.op](step,prior);digest=check(step,prior)
   if not isinstance(digest,str) or not re.fullmatch('[a-f0-9]{64}',digest):raise ValueError('missing verified stage receipt '+step.name)
   event(step,'verified')
  else:
   if not isinstance(digest,str) or not re.fullmatch('[a-f0-9]{64}',digest):raise ValueError('invalid reused receipt '+step.name)
   event(step,'reused')
  completed[step.name]=digest
 return dict(completed)

def execute(*,handlers,check,guard,event):return _execute(PLAN,OPS,handlers,check,guard,event)
def execute_fixture(root,fixture,*,handlers,check,guard,event):
 root=Path(root).absolute();fixture=Path(fixture).absolute();marker=fixture/'SYNTHETIC_ONLY'
 if root.resolve()!=root or fixture.resolve()!=fixture or root/'tmp' not in fixture.parents or marker.is_symlink() or not marker.is_file() or marker.read_text()!='phase5b-synthetic-fixture-v1\n':raise ValueError('isolated synthetic fixture required')
 return _execute(tuple(s for s in PLAN if s.op!='rehearsal'),OPS-{'rehearsal'},handlers,check,guard,event)
