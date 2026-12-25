"""Atomic storage for new annual crossed-seed accounts, using verified replay."""
import hashlib,json
from pathlib import Path
import numpy as np
import kernels4b,replay_bridge
from model_stage4b import _json,_npz,_require_guard,_preserve_uncommitted,_read_json,sha

def _digest(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def run(root,key,E,prediction,*,design_sha,forecast_commit_sha,grid,grid_identity,grid_hashes,exact_direction,replay_account,guard):
 _require_guard(guard)
 if key.inherited:raise ValueError('inherited account cannot be replayed as new')
 root=Path(root).resolve(strict=True);p=root/'accounts'/key.name
 if p.resolve()!=p or root not in p.parents:raise ValueError('unsafe account destination')
 p.mkdir(parents=True,mode=0o700,exist_ok=True)
 lo,end,annual_end=replay_bridge._bounds(key,None)
 if set(grid_hashes)!={f'{key.year}-{m:02}' for m in range(1,13)}:raise ValueError('grid provenance missing')
 spec={'key':key.name,'fold':key.fold,'upstream_seed':key.e,'gate_seed':key.g,'condition':key.condition,'arm':key.arm,'screen':'p20','design_sha256':design_sha,'forecast_commit_sha256':forecast_commit_sha,'clock_sha256':_digest(E.t),'breakout_sha256':_digest(E.b),'direction_sha256':_digest(prediction['p']),'grid_month_hashes':grid_hashes,'grid_source_identity':list(grid_identity),'lo':lo,'end':end,'annual_guard_end':annual_end,'execution_version':'phase4a-p20-gross-v1'}
 fp=hashlib.sha256(json.dumps(spec,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest();marker=p/'COMMIT.json';target=p/'account.npz'
 if marker.is_symlink():raise ValueError('unsafe account marker')
 if marker.exists():
  m=_read_json(marker)
  if m['status']!='pass' or m['pilot'] is not False or m['fingerprint']!=fp or m['spec']!=spec or sha(target)!=m['sha256']:raise ValueError('account commit mismatch')
  with np.load(target,allow_pickle=False) as z:out={k:z[k] for k in z.files}
  replay_bridge.validate(key,E.t,E.b,prediction['p'],grid,exact_direction,out)
  return m
 out=kernels4b.account(key,E,prediction,grid=grid,exact_direction=exact_direction,replay_account=replay_account)
 _require_guard(guard)
 if set(out)==set(replay_bridge.FIELDS)|{'terminal'}:out={k:out[k] for k in replay_bridge.FIELDS}
 if set(out)!=set(replay_bridge.FIELDS) or any(np.asarray(v).dtype.hasobject for v in out.values()):raise ValueError('unsafe account arrays')
 replay_bridge.validate(key,E.t,E.b,prediction['p'],grid,exact_direction,out)
 _preserve_uncommitted(target);_npz(target,out)
 with np.load(target,allow_pickle=False) as z:saved={k:z[k] for k in z.files}
 replay_bridge.compare_recovery(out,saved)
 m={'status':'pass','pilot':False,'spec':spec,'fingerprint':fp,'sha256':sha(target),'days':len(saved['daily'])};_json(marker,m);return m
