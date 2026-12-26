"""Authenticate and load the predecessor's bounded read-only market adapter."""
import importlib,json,sys
from pathlib import Path
import parent_audit5c as auth,scope5c
MANIFEST='db493291dd23caa784bcf070025fd2c9999c3c34a350719d78efd521abcec5b5'
MODULES=('context4b','gate_bridge','input_bridge','kernels4b','cross_keys','replay_bridge')
def open_parent(root,guard):
 if guard() is not True:raise RuntimeError('physical resource guard required')
 root=Path(root).resolve(strict=True)
 if scope5c.fixture(root):
  import fixture_parent5c
  return fixture_parent5c.Parent(root,guard)
 p=root.parent/'gate_hierarchical_moe_phase4b_20261225T084552Z';src=p/'phase4b_runner/src';manifest=p/'CODE_MANIFEST.json'
 if auth.sha(manifest)!=MANIFEST:raise ValueError('Phase 4B manifest identity')
 recorded=json.loads(manifest.read_text())
 for name in MODULES:
  path=src/(name+'.py')
  if auth.sha(path)!=recorded['src/'+name+'.py']:raise ValueError('parent source changed: '+name)
  loaded=sys.modules.get(name)
  if loaded is not None and Path(loaded.__file__).resolve()!=path:raise ValueError('foreign parent import: '+name)
 sys.path.insert(0,str(src))
 try:
  mod=importlib.import_module('context4b')
  for name in MODULES:
   loaded=sys.modules.get(name)
   if loaded is not None and Path(loaded.__file__).resolve()!=src/(name+'.py'):raise ValueError('wrong parent import: '+name)
  return mod.Parent(root,guard)
 finally:sys.path.remove(str(src))

def bounded_market(parent,lo,end):
 """Use authenticated predecessor readers for a physically bounded pilot."""
 if getattr(parent,'synthetic_only',False):return parent.bounded_market(lo,end)
 parent._guard();src=parent.src;sys.path.insert(0,str(src))
 try:
  mods={n:importlib.import_module(n) for n in ('grid4a','decimal4a','simulator','replay3d','replay4a')}
  for name,module in mods.items():
   path=src/(name+'.py')
   if Path(module.__file__).resolve()!=path or auth.sha(path)!=parent.manifest['src/'+name+'.py']:raise ValueError('wrong historical replay module '+name)
  grid=mods['grid4a'].Grid();dec=mods['decimal4a'].DecimalMidpoint();data=grid.read(lo,end);identity=grid._identity()
  if grid._identity()!=identity:raise ValueError('bounded midpoint source identity changed')
  return data,identity,dec.direction,mods['replay4a'].account
 finally:sys.path.remove(str(src))

def simulator_only(parent):
 """Authenticate the actual simulator without opening a historical grid."""
 if getattr(parent,'synthetic_only',False):return parent.simulator()
 parent._guard();src=parent.src;sys.path.insert(0,str(src))
 try:
  mods={n:importlib.import_module(n) for n in ('simulator','replay3d','replay4a')}
  for name,module in mods.items():
   path=src/(name+'.py')
   if Path(module.__file__).resolve()!=path or auth.sha(path)!=parent.manifest['src/'+name+'.py']:raise ValueError('wrong historical simulator module '+name)
  return mods['replay4a'].account
 finally:sys.path.remove(str(src))
