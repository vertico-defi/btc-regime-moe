"""Atomic verified X1H annual replay using authenticated historical simulator."""
import hashlib,json,os,tempfile,uuid
from pathlib import Path
import numpy as np
import gate_bridge5a,replay_bridge5a,hmmfit5a

def digest(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def run(root,key,E,prediction,*,design_sha,forecast_commit_sha,grid,grid_identity,grid_hashes,exact_direction,replay_account,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('annual replay requires guarded worker')
 if key.inherited or key.condition!='X1H':raise ValueError('inherited X1 cannot be re-run as a new account')
 if hmmfit5a.sha(root/'DESIGN_FROZEN.json')!=design_sha:raise ValueError('design changed')
 if not np.array_equal(prediction['timestamp'],E.t) or not np.array_equal(prediction['B'],E.b) or not np.array_equal(gate_bridge5a.mix(E.P,prediction['weights']),prediction['p']):raise ValueError('forecast reconstruction mismatch')
 forecast=root/'forecasts'/key.name/'COMMIT.json'
 if hmmfit5a.sha(forecast)!=forecast_commit_sha:raise ValueError('forecast commit changed')
 lo,end,annual_end=replay_bridge5a._bounds(key,None)
 if set(grid_hashes)!={f'{key.year}-{m:02}' for m in range(1,13)}:raise ValueError('grid provenance missing')
 spec={'key':key.name,'fold':key.fold,'upstream_seed':key.e,'gate_seed':key.g,'condition':key.condition,'arm':key.arm,'screen':'p20','design_sha256':design_sha,'forecast_commit_sha256':forecast_commit_sha,'clock_sha256':digest(E.t),'breakout_sha256':digest(E.b),'direction_sha256':digest(prediction['p']),'grid_month_hashes':grid_hashes,'grid_source_identity':list(grid_identity),'lo':lo,'end':end,'annual_guard_end':annual_end,'execution_version':'phase4a-p20-gross-v1'}
 fp=hashlib.sha256(json.dumps(spec,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest();folder=root/'accounts'/key.name;folder.mkdir(parents=True,mode=0o700,exist_ok=True);target=folder/'account.npz';marker=folder/'COMMIT.json'
 if marker.exists():
  if marker.is_symlink():raise ValueError('unsafe account marker')
  m=json.loads(marker.read_text())
  if m.get('status')!='pass' or m.get('pilot') is not False or m.get('fingerprint')!=fp or m.get('spec')!=spec or hmmfit5a.sha(target)!=m.get('sha256'):raise ValueError('account commit changed')
  with np.load(target,allow_pickle=False) as z:out={k:z[k].copy() for k in z.files}
  replay_bridge5a.validate(key,E.t,E.b,prediction['p'],grid,exact_direction,out);return m
 out=replay_bridge5a.replay(key,E.t,E.b,prediction['p'],grid,exact_direction,replay_account)
 if guard() is not True:raise RuntimeError('guard lost')
 if set(out)==set(replay_bridge5a.FIELDS)|{'terminal'}:out={k:out[k] for k in replay_bridge5a.FIELDS}
 if set(out)!=set(replay_bridge5a.FIELDS) or any(np.asarray(v).dtype.hasobject for v in out.values()):raise ValueError('account schema')
 replay_bridge5a.validate(key,E.t,E.b,prediction['p'],grid,exact_direction,out)
 if target.is_symlink():raise ValueError('unsafe account output')
 if target.exists():os.rename(target,target.with_name(target.name+'.interrupted.'+uuid.uuid4().hex))
 fd,tmp=tempfile.mkstemp(dir=folder,prefix='.account-',suffix='.npz')
 try:
  with os.fdopen(fd,'wb') as f:np.savez_compressed(f,**out);f.flush();os.fsync(f.fileno())
  os.link(tmp,target)
 finally:Path(tmp).unlink(missing_ok=True)
 with np.load(target,allow_pickle=False) as z:saved={k:z[k].copy() for k in z.files}
 replay_bridge5a.compare_recovery(out,saved);m={'status':'pass','pilot':False,'spec':spec,'fingerprint':fp,'sha256':hmmfit5a.sha(target),'days':len(saved['daily'])}
 hmmfit5a._write_once(marker,(json.dumps(m,sort_keys=True,allow_nan=False)+'\n').encode());return m
