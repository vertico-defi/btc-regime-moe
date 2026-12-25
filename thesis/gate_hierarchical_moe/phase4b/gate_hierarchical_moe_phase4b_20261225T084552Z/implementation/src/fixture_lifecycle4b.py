"""Synthetic-only lifecycle adaptation for the connected rehearsal.

Uses the same pilot, recovery, configuration and numerical model operations as
Lifecycle. The sole specialized operation is fixture freeze: it binds synthetic
input evidence instead of recursively demanding the outer rehearsal receipt.
This module is never accepted at the production workspace root.
"""
from pathlib import Path
import hashlib,json
import receipt4b
from cross_keys import KEYS,PILOT,SEEDS
from lifecycle4b import Lifecycle,PROTOCOL,read,sha

class FixtureLifecycle(Lifecycle):
 def _fixture_root(self):
  production=(Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase4b_20261225T084552Z').resolve(strict=True)
  if production/'tmp' not in self.root.parents or receipt4b._scope(self.root)!='synthetic':
   raise ValueError('fixture lifecycle requires isolated marked run/tmp descendant')
  return production
 def _design(self,prior):
  self.guard();production=self._fixture_root()
  if 'rehearsal' in prior:raise ValueError('recursive synthetic rehearsal')
  expected={'authenticate','diagonal_control'}|{'inherit/'+k.name for k in KEYS if k.inherited}
  if not expected.issubset(prior):raise ValueError('synthetic predecessor stages incomplete')
  psrc=production/'phase4b_runner/src';fsrc=self.root/'phase4b_runner/src'
  source={p.name:sha(p) for p in sorted(fsrc.glob('*.py'))}
  if source!={p.name:sha(p) for p in sorted(psrc.glob('*.py'))}:raise ValueError('fixture source differs from active implementation')
  launcher=sha(self.root/'phase4b_runner/launch.sh')
  if launcher!=sha(production/'phase4b_runner/launch.sh') or sha(self.root/'PROTOCOL.md')!=PROTOCOL:raise ValueError('fixture launcher or protocol changed')
  evidence={'SYNTHETIC_ONLY':sha(self.root/'SYNTHETIC_ONLY'),'PROTOCOL.md':sha(self.root/'PROTOCOL.md'),'space_budget.json':sha(self.root/'space_budget.json')}
  if sha(self.root/'space_budget.json')!=sha(production/'space_budget.json'):raise ValueError('fixture budget differs from protected run')
  for fold in (1,2,3):
   for seed in SEEDS:
    rel=f'inputs/fold{fold}_e{seed}.npz';p=self.root/rel
    if not p.is_file() or p.is_symlink():raise ValueError('synthetic upstream input missing '+rel)
    evidence[rel]=sha(p)
  counts={'upstream_packages':9,'cells':27,'new_gates':72,'inherited_gates':36,'scoring_slopes':108,'new_annual':72,'inherited_annual':36,'annual':108,'linked':36,'daily':39456,'contrasts':20,'intervals':60}
  design={'status':'frozen_complete','pipeline_integrated':True,'scope':'synthetic-only','protocol_sha256':PROTOCOL,
          'code_sha256':source,'launcher_sha256':launcher,'evidence_sha256':evidence,
          'registered_keys':[k.name for k in KEYS],'counts':counts,
          'training':{'optimizer':'Adam','lr':0.001,'betas':[0.9,0.999],'epsilon':1e-8,'batch':512,'max_epochs':300,'patience':20,'min_improvement':1e-7},
          'evaluation':{'screen':'p20','bootstrap_blocks':[7,3,14],'draws':5000,'primary':'T_off','costs':0,'reserved_start_ms':1767225600000},
          'limitations':'Synthetic fixture only; no real Phase 4A data, evidence or conclusions.'}
  return design,{'src/'+n:h for n,h in source.items()}|{'launch.sh':launcher}
 def _freeze_check(self,step,payload,root):
  self._fixture_root();d=read(root/'DESIGN_FROZEN.json');m=read(root/'CODE_MANIFEST.json')
  expected={'src/'+n:h for n,h in d['code_sha256'].items()}|{'launch.sh':d['launcher_sha256']}
  if (d.get('scope')!='synthetic-only' or d.get('status')!='frozen_complete' or d.get('pipeline_integrated') is not True
      or d.get('protocol_sha256')!=PROTOCOL or m!=expected or len(d.get('registered_keys',[]))!=108):raise ValueError('fixture freeze identity')
  source=root/'phase4b_runner/src'
  if {p.name for p in source.glob('*.py')}!=set(d['code_sha256']) or any(sha(source/n)!=h for n,h in d['code_sha256'].items()) or sha(root/'phase4b_runner/launch.sh')!=d['launcher_sha256']:raise ValueError('fixture frozen source changed')
  for rel,h in d['evidence_sha256'].items():
   p=root/rel
   if p.resolve()!=p or sha(p)!=h:raise ValueError('fixture frozen evidence changed '+rel)
