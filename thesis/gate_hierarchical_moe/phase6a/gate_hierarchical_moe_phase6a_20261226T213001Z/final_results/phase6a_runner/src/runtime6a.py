"""Authenticate and load only the read-only, bounded predecessor interfaces."""
import hashlib,importlib,json,sys
import scope6a
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];P=ROOT.parent/'gate_hierarchical_moe_phase4b_20261225T084552Z';SRC=P/'phase4b_runner/src'
MODULES=('context4b','gate_bridge','input_bridge','kernels4b','cross_keys','replay_bridge')
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for x in iter(lambda:f.read(1048576),b''):h.update(x)
 return h.hexdigest()
def parent(guard):
 if guard() is not True:raise RuntimeError('real resource guard required')
 if scope6a.fixture(ROOT):
  import fixture_parent6a
  return fixture_parent6a.Parent(ROOT,guard),fixture_parent6a.Upstream
 manifest=P/'CODE_MANIFEST.json'
 if sha(manifest)!='db493291dd23caa784bcf070025fd2c9999c3c34a350719d78efd521abcec5b5':raise ValueError('4B manifest identity')
 m=json.loads(manifest.read_text())
 for name in MODULES:
  path=SRC/(name+'.py');existing=sys.modules.get(name)
  if sha(path)!=m['src/'+name+'.py'] or (existing is not None and Path(existing.__file__).resolve()!=path):raise ValueError('upstream module binding '+name)
 sys.path.insert(0,str(SRC))
 try:
  c=importlib.import_module('context4b');keys=importlib.import_module('cross_keys')
  for name in MODULES:
   module=sys.modules.get(name)
   if module is not None and Path(module.__file__).resolve()!=SRC/(name+'.py'):raise ValueError('unexpected module origin '+name)
  return c.Parent(ROOT,guard),keys.Key
 finally:sys.path.remove(str(SRC))

def bounded_market(parent,lo,end):
 """Use authenticated 4A readers and only a physically bounded pilot grid."""
 if getattr(parent,'synthetic_only',False):return parent.bounded_market(lo,end)
 parent._guard();src=parent.src;sys.path.insert(0,str(src))
 try:
  modules={name:importlib.import_module(name) for name in ('grid4a','decimal4a','simulator','replay3d','replay4a')}
  for name,module in modules.items():
   path=src/(name+'.py')
   if Path(module.__file__).resolve()!=path or sha(path)!=parent.manifest['src/'+name+'.py']:raise ValueError('bounded reader source '+name)
  grid=modules['grid4a'].Grid();dec=modules['decimal4a'].DecimalMidpoint();data=grid.read(lo,end);identity=grid._identity()
  if grid._identity()!=identity:raise ValueError('grid source changed')
  return data,identity,dec.direction,modules['replay4a'].account
 finally:sys.path.remove(str(src))
