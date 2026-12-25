"""Private, content-addressed account storage for registered Phase 4A paths."""
import hashlib,json,os,uuid
from pathlib import Path
import numpy as np
from inputs4a import ROOT
from feature_stage4a import sha,atomic
from registry4a import canonical
from inference4a import KEYS,LENGTHS
from metrics4a import economics

TOL=2e-10
FIELDS=('available','calls','orders','trades','daily','extrema','equity','position','pending','scheduled','midnight','midnight_quote','entry_price','exit_price')

def _key(k):return '|'.join(k)
def _safe(fold,seed,key):
 if fold not in (1,2,3) or seed not in (42,43,44) or key not in KEYS:raise ValueError('invalid canonical account')
 return ROOT/f'cells/fold{fold}_seed{seed}/accounts'/'_'.join(key)

def fingerprint(spec):
 required={'design_sha256','forecast_sha256','clock_sha256','breakout_sha256','grid_month_hashes','grid_source_identity','fold','seed','policy','cutoff','lo','end'}
 if set(spec)!=required or not spec['grid_month_hashes']:raise ValueError('incomplete account input binding')
 return hashlib.sha256(json.dumps(spec,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def quarantine_uncommitted(paths):
 for path in paths:
  if path.is_symlink():raise ValueError('unsafe uncommitted account artifact')
  if path.exists():os.replace(path,path.with_name(path.name+'.interrupted.'+uuid.uuid4().hex))

def _validate(out,expected):
 daily=out['daily'];ext=out['extrema'];tr=out['trades'];orders=out['orders'];n=len(out['calls'])
 if daily.ndim!=1 or len(daily)!=LENGTHS[expected['fold']-1] or ext.shape!=(5,) or orders.shape!=(n,) or orders.dtype!=bool or tr.dtype.names is None or 'ret' not in tr.dtype.names or len(tr)>orders.sum():raise ValueError('account array geometry')
 for k in ('available','equity','position','pending','scheduled'):
  if out[k].shape!=(n,):raise ValueError('decision state geometry')
 if not np.isfinite(daily).all() or not np.isfinite(ext).all() or not np.isfinite(tr['ret']).all() or np.any(daily<=-1) or np.any(tr['ret']<=-1):raise ValueError('invalid account economics')
 if abs(np.prod(1+daily)-ext[2])>TOL or abs(np.prod(1+tr['ret'])-ext[2])>TOL or ext[4]!=2*len(tr):raise ValueError('account economics mismatch')
 economics([daily[None,:]],[ext[None,:]])

def verify(path,expected):
 marker=json.loads((path/'COMMIT.json').read_text());data=path/'account.npz'
 if marker.get('status')!='pass' or marker.get('pilot') is not False or marker['fingerprint']!=fingerprint(expected) or sha(data)!=marker['sha256']:raise ValueError('account commit mismatch')
 with np.load(data,allow_pickle=False) as z:
  if set(z.files)!=set(FIELDS):raise ValueError('incomplete account fields')
  out={k:z[k] for k in FIELDS}
 _validate(out,expected)
 return out

def commit(fold,seed,key,spec,out):
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('account persistence requires guard')
 path=_safe(fold,seed,key)
 if spec['fold']!=fold or spec['seed']!=seed or spec['policy']!=_key(key):raise ValueError('account specification mismatch')
 if (path/'COMMIT.json').exists():return verify(path,spec)
 path.mkdir(mode=0o700,parents=True,exist_ok=True);target=path/'account.npz';tmp=path/'account.tmp.npz'
 quarantine_uncommitted((target,tmp,path/'COMMIT.json.tmp'))
 values={k:np.asarray(out[k]) for k in FIELDS}
 if any(x.dtype.hasobject for x in values.values()):raise ValueError('unsafe object account arrays')
 _validate(values,spec)
 with tmp.open('wb') as f:np.savez_compressed(f,**values);f.flush();os.fsync(f.fileno())
 os.replace(tmp,target);atomic(str((path/'COMMIT.json').relative_to(ROOT)),{'status':'pass','pilot':False,'fingerprint':fingerprint(spec),'sha256':sha(target),'spec':spec})
 return verify(path,spec)

def commit_cell(fold,seed,specs,design_sha256):
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('cell persistence requires guard')
 if set(specs)!=set(KEYS):raise ValueError('canonical account key mismatch')
 out=[];ext=[];refs={}
 for key in KEYS:
  spec=specs[key];path=_safe(fold,seed,key);r=verify(path,spec);out.append(r['daily']);ext.append(r['extrema']);refs[_key(key)]=sha(path/'COMMIT.json')
 root=ROOT/f'cells/fold{fold}_seed{seed}';target=root/'economics.npz';marker=root/'COMMIT.json';data={'returns':np.stack(out),'extrema':np.stack(ext),'valid':np.ones_like(np.stack(out),dtype=bool),'keys':np.array([_key(k) for k in KEYS])}
 if marker.exists():
  m=json.loads(marker.read_text())
  if sha(target)!=m['economics_sha256'] or m['accounts']!=refs or m['design_sha256']!=design_sha256:raise ValueError('cell commit mismatch')
  return m
 root.mkdir(mode=0o700,parents=True,exist_ok=True);tmp=root/'economics.tmp.npz'
 quarantine_uncommitted((target,tmp,root/'COMMIT.json.tmp'))
 with tmp.open('wb') as f:np.savez_compressed(f,**data);f.flush();os.fsync(f.fileno())
 os.replace(tmp,target);meta={'status':'pass','pilot':False,'fold':fold,'seed':seed,'design_sha256':design_sha256,'economics_sha256':sha(target),'accounts':refs}
 atomic(str(marker.relative_to(ROOT)),meta);return meta
