"""Registered serial Phase 5A stage plan; requires all real handlers."""
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
import re
from keys5a import KEYS,Key

@dataclass(frozen=True)
class Step:
 op:str;key:Key|None=None;fold:int|None=None
 @property
 def name(self):
  if self.key is not None:return self.op+'/'+self.key.name
  if self.fold is not None:return self.op+'/fold'+str(self.fold)
  return self.op

def stages():
 yield Step('authenticate')
 for k in KEYS:
  if k.inherited:yield Step('inherit',k)
 for op in ('control','rehearsal','freeze','queue_implementation'):yield Step(op)
 yield Step('hmm',fold=1);yield Step('rank',fold=1)
 pilot=[Key(1,42,43,'X1H',a) for a in ('A','N')]
 for k in pilot:yield Step('gate',k);yield Step('forecast',k)
 for op in ('pilot','recovery','config','queue_pilot'):yield Step(op)
 for fold in (1,2,3):
  if fold>1:yield Step('hmm',fold=fold);yield Step('rank',fold=fold)
  for k in KEYS:
   if k.fold==fold and not k.inherited:
    if k not in pilot:yield Step('gate',k);yield Step('forecast',k)
    yield Step('annual',k)
 yield Step('verify_all_annual')
 for k in KEYS:yield Step('score',k)
 for op in ('diagnostics','analysis','report','science','archive','verify_archive','queue_final_results','verify_publication','verify_final'):yield Step(op)

PLAN=tuple(stages());OPS=frozenset(s.op for s in PLAN)
if len({s.name for s in PLAN})!=len(PLAN):raise RuntimeError('stage identity collision')
if sum(s.op=='gate' for s in PLAN)!=54 or sum(s.op=='annual' for s in PLAN)!=54 or sum(s.op=='score' for s in PLAN)!=108:raise RuntimeError('incorrect Phase 5A inventory')

def _execute(plan,ops,handlers,check,guard,event):
 if set(handlers)!=ops or not all(callable(v) for v in handlers.values()) or not all(callable(v) for v in (check,guard,event)):raise ValueError('all actual stage callbacks and verifiers are required')
 completed={};prior=MappingProxyType(completed)
 for step in plan:
  if guard() is not True:raise RuntimeError('guard lost')
  digest=check(step,prior)
  if digest is None:
   event(step,'starting');handlers[step.op](step,prior);digest=check(step,prior);event(step,'verified')
  else:event(step,'reused')
  if not isinstance(digest,str) or not re.fullmatch('[a-f0-9]{64}',digest):raise ValueError('missing verified stage receipt '+step.name)
  completed[step.name]=digest
 return dict(completed)

def execute(*,handlers,check,guard,event):return _execute(PLAN,OPS,handlers,check,guard,event)
def execute_fixture(root,fixture,*,handlers,check,guard,event):
 root=Path(root).absolute();fixture=Path(fixture).absolute();marker=fixture/'SYNTHETIC_ONLY'
 if root.resolve()!=root or fixture.resolve()!=fixture or root/'tmp' not in fixture.parents or marker.is_symlink() or not marker.is_file() or marker.read_text()!='phase5a-synthetic-fixture-v1\n':raise ValueError('isolated synthetic fixture required')
 return _execute(tuple(s for s in PLAN if s.op!='rehearsal'),OPS-{'rehearsal'},handlers,check,guard,event)
