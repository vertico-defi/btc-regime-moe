"""Load only the authenticated, read-only Phase 4B parent adapter."""
import hashlib,importlib,json,sys
from pathlib import Path

def sha(path):
 path=Path(path).absolute()
 if path.is_symlink() or path.resolve()!=path or not path.is_file():raise ValueError('unsafe/missing parent source')
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

MANIFEST='db493291dd23caa784bcf070025fd2c9999c3c34a350719d78efd521abcec5b5'
MODULES=('context4b','gate_bridge','input_bridge','kernels4b','cross_keys','replay_bridge')
def open_parent(root,guard):
 root=Path(root).resolve(strict=True)
 if not callable(guard) or guard() is not True:raise RuntimeError('physical resource guard required')
 import receipt5b
 if receipt5b._scope(root)=='synthetic':
  import fixture_parent5b
  return fixture_parent5b.FixtureParent(root,guard),fixture_parent5b.PriorKey
 predecessor=root.parent/'gate_hierarchical_moe_phase4b_20261225T084552Z';src=predecessor/'phase4b_runner/src';manifest=predecessor/'CODE_MANIFEST.json'
 if sha(manifest)!=MANIFEST:raise ValueError('Phase 4B manifest identity')
 recorded=json.loads(manifest.read_text())
 for name in MODULES:
  if sha(src/(name+'.py'))!=recorded['src/'+name+'.py']:raise ValueError('changed parent source '+name)
  loaded=sys.modules.get(name)
  if loaded is not None and Path(loaded.__file__).resolve()!=src/(name+'.py'):raise ValueError('foreign imported parent module '+name)
 sys.path.insert(0,str(src))
 try:
  module=importlib.import_module('context4b');keys=importlib.import_module('cross_keys')
  for name in MODULES:
   loaded=sys.modules.get(name)
   if loaded is not None and Path(loaded.__file__).resolve()!=src/(name+'.py'):raise ValueError('wrong parent module '+name)
  return module.Parent(root,guard),keys.Key
 finally:sys.path.remove(str(src))
