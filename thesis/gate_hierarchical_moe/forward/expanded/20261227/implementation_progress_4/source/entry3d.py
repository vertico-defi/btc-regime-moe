"""Frozen 2025-vintage 3D entry value and frequency screens; no fitting."""
import hashlib,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];P=ROOT.parent/'gate_hierarchical_moe_phase3d_20261224T081945Z';DESIGN='37ae9e632d60022a99661475e9a5a0b3f1fe622ecec98564f3768a9cb6f12282';CONFIG='88f79a5b7b4f2decbd97294d29d6d7be43e40d95c6a8632315872a7abe6b7feb'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def readj(p):return json.loads(p.read_text())
class Models:
 def __init__(self):
  if sha(P/'DESIGN_FROZEN.json')!=DESIGN or sha(P/'CONFIG_FROZEN.json')!=CONFIG or readj(P/'PHASE3D_COMPLETE.json').get('status')!='PHASE3D_COMPLETE':raise ValueError('Phase 3D completion identity')
  rules=readj(P/'RULES_2025.json')
  if rules['config']!=CONFIG or rules['year']!=2025:raise ValueError('Phase 3D vintage')
  self.models={}
  for seed in (42,43,44):
   path=P/'models'/f'fold3_seed{seed}.json';receipt=readj(path.with_name(path.name+'.receipt.json'));m=readj(path)
   if sha(path)!=rules['models'][str(seed)] or sha(path)!=receipt['sha256'] or receipt['key'][:4]!=[DESIGN,'entry-model',3,seed] or m['year']!=2025 or m['seed']!=seed:raise ValueError('Phase 3D model binding')
   if m['feature_order']!=['b','m','b*m'] or len(m['beta'])!=3 or len(m['mean'])!=3 or len(m['scale'])!=3 or len(m['active'])!=3 or (m['cutoff'] is not None and not 0<=m['cutoff']<=1):raise ValueError('Phase 3D model metadata')
   self.models[seed]=m
 def screen(self,seed,b,p,native):
  m=self.models[seed]
  if not np.isfinite([b,p,native]).all() or not (0<=b<=1 and 0<=p<=1 and 0<native<1):raise ValueError('invalid screen inputs')
  side=1 if p>=.55 else -1 if p<=.45 else 0;mag=2*(p if side>0 else 1-p)-1;x=np.asarray([b,mag,b*mag]);active=np.asarray(m['active'],dtype=bool);scale=np.asarray(m['scale']);z=(x-np.asarray(m['mean']))/np.where(active,scale,1)*active;value=float(m['alpha']+np.sum(z*np.asarray(m['beta'])));cutoff=m['cutoff']
  if not np.isfinite(value):raise ValueError('invalid entry value')
  return {'value':{'call':side if b>=native and value>0 else 0,'predicted_value_bps':value},'matched':{'call':side if cutoff is not None and b>=native and b>=cutoff else 0,'cutoff':cutoff}}
