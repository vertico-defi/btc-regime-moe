"""Join authenticated bounded 2022--2025 common-clock HMM emissions."""
import json,os,tempfile
import numpy as np
from preflight5a import sha

START=1640995200000;STOP=1767225600000
def run(root,ctx):
 if ctx.guard() is not True:raise RuntimeError('clock extraction requires resource guard')
 if not (root/'receipts/preliminary_authentication.json').is_file():raise ValueError('predecessor authentication required')
 base=root.parent;p4a=base/'gate_hierarchical_moe_phase4a_20261224T143203Z';p2=base/'gate_hierarchical_moe_phase2_20261221T095433Z/data/development_features.npz'
 with np.load(p2,allow_pickle=False) as z:
  t=z['timestamp']
  if t.dtype!=np.int64 or t.ndim!=1 or not len(t) or np.any(np.diff(t)<=0) or np.any(t>=STOP):raise ValueError('Phase 2 array is not wholly pre-2026')
  logv=z['log_v']
 if logv.shape!=t.shape or not np.isfinite(logv).all():raise ValueError('invalid Phase 2 log volatility')
 design=json.loads((p4a/'DESIGN_FROZEN.json').read_text());times=[];observations=[];month_counts={}
 for year in range(2022,2026):
  for month in range(1,13):
   if ctx.guard() is not True:raise RuntimeError('guard lost')
   label=f'{year:04d}-{month:02d}';p=p4a/'features'/(label+'.npz')
   if p.is_symlink() or p.resolve()!=p or sha(p)!=design['feature_months'][label]:raise ValueError('feature month changed '+label)
   with np.load(p,allow_pickle=False) as z:
    ts=z['selected_timestamp'];u=z['U']
   if ts.dtype!=np.int64 or ts.ndim!=1 or u.shape!=(len(ts),8) or np.any(ts<START) or np.any(ts>=STOP) or np.any(ts%60000) or np.any(np.diff(ts)<=0) or not np.isfinite(u).all():raise ValueError('invalid feature clock '+label)
   pos=np.searchsorted(t,ts)
   if np.any(pos>=len(t)) or not np.array_equal(t[pos],ts):raise ValueError('Phase 2 exact timestamp join '+label)
   values=np.column_stack((logv[pos],u[:,1])).astype(np.float64,copy=False)
   if not np.isfinite(values).all():raise ValueError('nonfinite emission '+label)
   times.append(ts);observations.append(values);month_counts[label]=len(ts)
 times=np.concatenate(times);observations=np.concatenate(observations)
 if len(times)!=2040251 or np.any(np.diff(times)<=0):raise ValueError('common-clock count or chronology mismatch: '+str(len(times)))
 out=root/'data/hmm_emissions.npz';out.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 if out.exists():raise ValueError('clock output already exists; verify receipt before reuse')
 fd,tmp=tempfile.mkstemp(dir=out.parent,prefix='.emissions-',suffix='.npz');os.close(fd)
 try:
  np.savez(tmp,timestamp=times,raw=observations)
  with open(tmp,'rb') as f:os.fsync(f.fileno())
  os.link(tmp,out)
 finally:os.unlink(tmp)
 result={'status':'pass_clock_join','rows':len(times),'columns':['log_volatility','signed_10m_displacement'],'months':month_counts,'output_sha256':sha(out),'limitations':'price-grid sample checks, P-transform checks, temporal test and fold membership remain outstanding'}
 path=root/'receipts/hmm_clock_join.json';fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'stage':'hmm_clock_join','status':'verified','rows':len(times)}),flush=True)
