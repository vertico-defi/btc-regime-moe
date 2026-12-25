"""Durable, dependency-bound local stage receipts.

This module binds bytes; callers must supply stage-specific scientific validation.
A matching hash is not by itself proof that an experiment stage is valid.
"""
from __future__ import annotations
import hashlib,json,os,re,tempfile
from pathlib import Path

PROTOCOL='d371c6efd9e35d5f0f83e8b388fd958e020ab66fd6c5dd0bdf1bbd7b25feadf6'
HEX=re.compile(r'[0-9a-f]{64}\Z')

def sha(path):
 path=Path(path).absolute()
 if path.is_symlink() or path.resolve()!=path or not path.is_file():raise ValueError('unsafe/missing hash input '+str(path))
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

def _root(root):
 p=Path(root).absolute()
 if not p.is_dir() or p.resolve()!=p or p.is_symlink():raise ValueError('unsafe receipt root')
 return p

def _path(root,rel):
 if not isinstance(rel,str) or not rel or '\\' in rel:raise ValueError('bad artifact name')
 p=Path(rel)
 if p.is_absolute() or any(v in ('.','..') for v in p.parts):raise ValueError('unsafe artifact path')
 out=root/p
 if out.resolve()!=out or not out.is_file() or out.is_symlink():raise ValueError('missing or unsafe artifact '+rel)
 return out

def _scope(root):
 # Scope is inferred from the physical root, never supplied by a caller.
 # In particular a synthetic fixture cannot write production-scoped receipts.
 production=(Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase5a_20261225T152253Z').absolute()
 marker=root/'SYNTHETIC_ONLY'
 if root==production:
  if marker.exists() or marker.is_symlink():raise ValueError('synthetic marker in production root')
  return 'production'
 if production/'tmp' in root.parents:
  if marker.is_symlink() or not marker.is_file() or marker.read_text()!='phase5a-synthetic-fixture-v1\n':raise ValueError('synthetic fixture marker required')
  return 'synthetic'
 if marker.exists() or marker.is_symlink():
  if marker.is_symlink() or not marker.is_file() or marker.read_text()!='phase5a-synthetic-fixture-v1\n':raise ValueError('invalid synthetic fixture marker')
  return 'synthetic'
 # Independent unit-test roots are not production fixtures.
 return 'production'

def _receipt(root,step):
 # Stage names and keys are generated from the registered stageplan, not paths from files.
 if not re.fullmatch(r'[a-z_]+(?:/fold[123](?:_e(?:42|43|44)_g(?:42|43|44)_X1H?_[AN]_p20)?)?',step.name):
  raise ValueError('unsafe stage identity')
 return root/'receipts'/'stages'/(step.name+'.json')

def _deps(prior):
 v=dict(prior)
 if any(not isinstance(k,str) or not isinstance(d,str) or not HEX.fullmatch(d) for k,d in v.items()):raise ValueError('invalid dependencies')
 return v

def _bytes(payload):return (json.dumps(payload,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()

def read_verified(root,step,prior,*,scientific_check):
 """Return receipt digest or None only for an absent receipt.

 scientific_check(step, payload, root) must independently re-read scientific
 objects and raise on failure. It may never create or modify any artifact.
 """
 root=_root(root);path=_receipt(root,step)
 if not callable(scientific_check):raise TypeError('stage-specific validation required')
 if path.is_symlink():raise ValueError('unsafe stage receipt')
 if not path.exists():return None
 if path.resolve()!=path or not path.is_file():raise ValueError('unsafe stage receipt')
 data=path.read_bytes();p=json.loads(data)
 if set(p)!={'schema','protocol_sha256','scope','step','dependencies','artifacts','metadata'} or p['schema']!='phase5a-stage-receipt-v1' or p['scope']!=_scope(root) or p['protocol_sha256']!=PROTOCOL or p['step']!=step.name or p['dependencies']!=_deps(prior) or not isinstance(p['metadata'],dict) or not isinstance(p['artifacts'],dict):raise ValueError('foreign or changed stage receipt '+step.name)
 for name,item in p['artifacts'].items():
  if set(item)!={'bytes','sha256'} or not isinstance(item['bytes'],int) or item['bytes']<0 or not isinstance(item['sha256'],str) or not HEX.fullmatch(item['sha256']):raise ValueError('invalid artifact descriptor')
  q=_path(root,name)
  if q.stat().st_size!=item['bytes'] or sha(q)!=item['sha256']:raise ValueError('stage artifact changed '+name)
 scientific_check(step,p,root)
 return hashlib.sha256(data).hexdigest()

def commit(root,step,prior,*,artifacts,metadata,scientific_check):
 """Create once, with synced bytes; reject conflicting or unsafe artifacts."""
 root=_root(root)
 if not isinstance(artifacts,(list,tuple)) or not artifacts or len(set(artifacts))!=len(artifacts) or not isinstance(metadata,dict) or not callable(scientific_check):raise ValueError('stage evidence required')
 desc={}
 for name in sorted(artifacts):
  p=_path(root,name);desc[name]={'bytes':p.stat().st_size,'sha256':sha(p)}
 payload={'schema':'phase5a-stage-receipt-v1','protocol_sha256':PROTOCOL,'scope':_scope(root),'step':step.name,'dependencies':_deps(prior),'artifacts':desc,'metadata':metadata}
 scientific_check(step,payload,root)
 path=_receipt(root,step);path.parent.mkdir(parents=True,mode=0o700,exist_ok=True)
 if path.parent.resolve()!=path.parent:raise ValueError('unsafe receipt directory')
 data=_bytes(payload)
 if path.is_symlink():raise ValueError('unsafe stage receipt')
 if path.exists():
  if path.is_symlink() or path.read_bytes()!=data:raise ValueError('committed stage cannot be replaced')
 else:
  fd,tmp=tempfile.mkstemp(prefix='.stage-',dir=path.parent)
  try:
   with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
   os.link(tmp,path)
   d=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
   try:os.fsync(d)
   finally:os.close(d)
  finally:os.unlink(tmp)
 return read_verified(root,step,prior,scientific_check=scientific_check)
