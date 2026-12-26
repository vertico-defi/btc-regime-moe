"""Atomic, fingerprint-bound immutable artifacts for the Phase 5B scheduler."""
import hashlib,io,json,os,tempfile
from pathlib import Path
import numpy as np

def encode(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def put_once(path,data):
 path=Path(path);path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 if path.is_symlink():raise ValueError('unsafe artifact path')
 if path.exists():
  if not path.is_file() or path.read_bytes()!=data:raise ValueError('committed artifact differs '+str(path))
  return
 fd,tmp=tempfile.mkstemp(prefix='.pending-',dir=path.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  os.link(tmp,path);d=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(d)
  finally:os.close(d)
 finally:Path(tmp).unlink(missing_ok=True)
def commit(folder,kind,key,binding,payload,*,before_payload=None):
 folder=Path(folder);binding_bytes=encode(binding);data=encode(payload);record={'schema':'phase6a-immutable-unit-v1','kind':kind,'key':key,'binding_sha256':sha(binding_bytes),'payload_sha256':sha(data)}
 put_once(folder/'binding.json',binding_bytes)
 if before_payload is not None:before_payload()
 put_once(folder/'payload.json',data);put_once(folder/'COMMIT.json',encode(record));return record
def verify(folder,kind,key,binding):
 folder=Path(folder);marker=folder/'COMMIT.json'
 if marker.is_symlink():raise ValueError('unsafe commitment')
 if not marker.exists():return None
 binding_path=folder/'binding.json';payload_path=folder/'payload.json'
 for p in (binding_path,payload_path):
  if p.is_symlink() or not p.is_file() or p.resolve()!=p:raise ValueError('unsafe committed artifact')
 rec=json.loads(marker.read_text());bb=binding_path.read_bytes();data=payload_path.read_bytes();expected={'schema':'phase6a-immutable-unit-v1','kind':kind,'key':key,'binding_sha256':sha(encode(binding)),'payload_sha256':sha(data)}
 if rec!=expected or bb!=encode(binding):raise ValueError('changed or stale commitment')
 return json.loads(data)

def commit_arrays(folder,kind,key,binding,arrays,*,compress=False,before_payload=None):
 """Commit an immutable NPZ and bind it to its full dependency identity."""
 if not arrays or any(not isinstance(k,str) or not k or '/' in k or not isinstance(v,np.ndarray) or v.dtype.hasobject for k,v in arrays.items()):raise ValueError('invalid numerical artifact')
 if type(compress) is not bool:raise ValueError('invalid compression flag')
 out=io.BytesIO();(np.savez_compressed if compress else np.savez)(out,**arrays);payload=out.getvalue();folder=Path(folder)
 put_once(folder/'binding.json',encode(binding))
 if before_payload is not None:before_payload()
 put_once(folder/'arrays.npz',payload)
 record={'schema':'phase6a-immutable-arrays-v1','kind':kind,'key':key,'binding_sha256':sha(encode(binding)),'arrays_sha256':sha(payload),'arrays':sorted(arrays)}
 put_once(folder/'COMMIT.json',encode(record));return record

def verify_arrays(folder,kind,key,binding):
 folder=Path(folder);marker=folder/'COMMIT.json'
 if marker.is_symlink():raise ValueError('unsafe commitment')
 if not marker.exists():return None
 for p in (marker,folder/'binding.json',folder/'arrays.npz'):
  if p.is_symlink() or not p.is_file() or p.resolve()!=p:raise ValueError('unsafe committed arrays')
 bb=(folder/'binding.json').read_bytes();payload=(folder/'arrays.npz').read_bytes();rec=json.loads(marker.read_text())
 if bb!=encode(binding) or rec.get('binding_sha256')!=sha(bb) or rec.get('arrays_sha256')!=sha(payload):raise ValueError('changed or stale array commitment')
 with np.load(io.BytesIO(payload),allow_pickle=False) as z:
  arrays={name:z[name] for name in z.files}
 expected={'schema':'phase6a-immutable-arrays-v1','kind':kind,'key':key,'binding_sha256':sha(encode(binding)),'arrays_sha256':sha(payload),'arrays':sorted(arrays)}
 if bb!=encode(binding) or rec!=expected or any(v.dtype.hasobject for v in arrays.values()):raise ValueError('changed or stale array commitment')
 return arrays
