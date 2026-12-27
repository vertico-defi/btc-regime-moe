"""Use only the hash-bound WebSocket source shipped with the original service."""
import hashlib,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];VENDOR=ROOT.parent/'gate_moe_forward/.vendor'
def ensure():
 if not sys.flags.isolated or not sys.flags.dont_write_bytecode:raise ValueError('isolated interpreter without bytecode writes required')
 if 'websockets' in sys.modules:raise ValueError('WebSocket module was imported before vendor validation')
 binding=ROOT/'vendor_binding.json'
 if binding.is_symlink() or not binding.is_file() or VENDOR.is_symlink():raise ValueError('missing or unsafe vendor binding')
 manifest=json.loads(binding.read_text());package=VENDOR/'websockets';meta=VENDOR/'websockets-15.0.1.egg-info/PKG-INFO'
 if package.is_symlink() or manifest.get('status')!='bound_existing_websocket_sources' or manifest.get('version')!='15.0.1':raise ValueError('vendor identity mismatch')
 files=sorted(package.rglob('*.py'))+[meta];actual={}
 for p in files:
  if p.is_symlink() or not p.is_file() or VENDOR not in p.resolve().parents:raise ValueError('unsafe vendor source')
  actual[str(p.relative_to(VENDOR))]=hashlib.sha256(p.read_bytes()).hexdigest()
 if actual!=manifest.get('files'):raise ValueError('vendored WebSocket source changed')
 unused=Path('/tmp')/('gate-five-no-bytecode-'+str(os.getpid()))
 if unused.exists():raise ValueError('unsafe bytecode isolation path')
 sys.pycache_prefix=str(unused);sys.path.insert(0,str(VENDOR))
 import websockets
 if Path(websockets.__file__).resolve()!=package.resolve()/'__init__.py' or websockets.__version__!='15.0.1':raise ValueError('unexpected WebSocket implementation')
 return websockets
