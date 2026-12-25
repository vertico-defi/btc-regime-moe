"""Checkpointed deterministic HMM EM; only callable under a sealed design."""
import hashlib,json,os,tempfile,uuid
from pathlib import Path
import numpy as np
import hmm5a

def sha(path):
 path=Path(path).absolute()
 if path.is_symlink() or path.resolve()!=path or not path.is_file():raise ValueError('unsafe or missing hash input '+str(path))
 h=hashlib.sha256()
 with path.open('rb') as f:
  for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
 return h.hexdigest()

def array_sha(*items):
 h=hashlib.sha256()
 for x in items:
  a=np.ascontiguousarray(x);h.update(str(a.dtype).encode());h.update(json.dumps(a.shape).encode());h.update(memoryview(a).cast('B'))
 return h.hexdigest()

def _write_once(path,content):
 path=Path(path);path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 if path.is_symlink():raise ValueError('unsafe artifact')
 if path.exists():
  if path.read_bytes()!=content:raise ValueError('committed artifact changed '+str(path))
  return
 fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.pending-')
 try:
  with os.fdopen(fd,'wb') as f:f.write(content);f.flush();os.fsync(f.fileno())
  os.link(tmp,path)
  d=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(d)
  finally:os.close(d)
 finally:Path(tmp).unlink(missing_ok=True)

def _commit(folder,iteration,theta,meta):
 folder.mkdir(mode=0o700,parents=True,exist_ok=True);data=folder/f'iteration_{iteration:03d}.npz';marker=folder/f'iteration_{iteration:03d}.json'
 if marker.exists():raise ValueError('refusing to overwrite committed iteration')
 if data.is_symlink():raise ValueError('unsafe iteration artifact')
 if data.exists():os.rename(data,data.with_name(data.name+'.interrupted.'+uuid.uuid4().hex))
 fd,tmp=tempfile.mkstemp(dir=folder,prefix='.iteration-',suffix='.npz')
 try:
  with os.fdopen(fd,'wb') as f:np.savez(f,pi=theta[0],P=theta[1],mu=theta[2],var=theta[3]);f.flush();os.fsync(f.fileno())
  os.link(tmp,data)
 finally:Path(tmp).unlink(missing_ok=True)
 meta=dict(meta,iteration=iteration,arrays_sha256=sha(data));_write_once(marker,(json.dumps(meta,sort_keys=True,allow_nan=False)+'\n').encode());return sha(marker)

def fit_start(root,fold,start,t,z,library,design_sha,guard,event=lambda v:None):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('HMM fit requires guarded worker')
 design=root/'DESIGN_FROZEN.json'
 if design.is_symlink() or not design.is_file() or sha(design)!=design_sha:raise ValueError('sealed design required before HMM fit')
 if fold not in (1,2,3) or start not in (0,1,2):raise ValueError('unregistered HMM fit')
 t,z,_=hmm5a.validate(t,z,hmm5a.initial(start))
 from datetime import datetime,timezone
 lo=1640995200000;hi=int(datetime(2021+fold,8,1,tzinfo=timezone.utc).timestamp()*1000);cut=lo+(hi-lo)*85//100
 if t[0]<lo or t[-1]>=cut:raise ValueError('HMM fit outside unsupervised A-fit period')
 fingerprint=array_sha(t,z)
 folder=root/'hmm'/f'fold{fold}'/f'start{start}';folder.mkdir(mode=0o700,parents=True,exist_ok=True)
 prev=None;theta=None;history=[];streak=0
 for i in range(101):
  marker=folder/f'iteration_{i:03d}.json'
  if not marker.exists():break
  if marker.is_symlink():raise ValueError('unsafe HMM checkpoint')
  item=json.loads(marker.read_text());data=folder/f'iteration_{i:03d}.npz'
  if item.get('iteration')!=i or item.get('previous_sha256')!=prev or item.get('design_sha256')!=design_sha or item.get('input_sha256')!=fingerprint or item.get('start')!=start or item.get('fold')!=fold or data.is_symlink() or sha(data)!=item.get('arrays_sha256'):raise ValueError('HMM checkpoint chain mismatch')
  with np.load(data,allow_pickle=False) as x:theta=tuple(x[n].copy() for n in ('pi','P','mu','var'))
  hmm5a.validate(t,z,theta);history.append(float(item['objective']));prev=sha(marker)
  if i and history[-1]<history[-2]-1e-9:raise ValueError('HMM objective decreased')
  streak=streak+1 if i and abs(history[-1]-history[-2])<=1e-6 else 0
  if streak>=3 and (folder/f'iteration_{i+1:03d}.json').exists():raise ValueError('HMM checkpoint after convergence')
 if theta is None:
  theta=hmm5a.initial(start);score=hmm5a.objective(t,z,theta,library)
  if not np.isfinite(score):raise ArithmeticError('nonfinite initial objective')
  prev=_commit(folder,0,theta,{'previous_sha256':None,'design_sha256':design_sha,'input_sha256':fingerprint,'fold':fold,'start':start,'objective':score});history=[score]
 while len(history)<=100 and streak<3:
  if guard() is not True:raise RuntimeError('lost resource guard')
  candidate,diagnostics=hmm5a.em_step(t,z,theta,library,return_diagnostics=True);score=hmm5a.objective(t,z,candidate,library)
  if not np.isfinite(score) or score<history[-1]-1e-9:raise ArithmeticError('nonmonotone HMM objective at update '+str(len(history)))
  streak=streak+1 if abs(score-history[-1])<=1e-6 else 0;i=len(history)
  prev=_commit(folder,i,candidate,{'previous_sha256':prev,'design_sha256':design_sha,'input_sha256':fingerprint,'fold':fold,'start':start,'objective':score,'state_mass':diagnostics['state_mass'],'floored_variances':diagnostics['floored_variances']});theta=candidate;history.append(score)
  event({'phase':'hmm_em','fold':fold,'start':start,'iteration':i,'objective':score,'consecutive_small_changes':streak,**diagnostics})
 status='converged' if streak>=3 else 'capped'
 return {'fold':fold,'start':start,'status':status,'final_objective':history[-1],'iterations':len(history)-1,'history':history,'checkpoint_sha256':prev,'input_sha256':fingerprint},theta

def select(attempts):
 if len(attempts)!=3 or {x['start'] for x in attempts}!={0,1,2} or any(x['status'] not in ('converged','capped') or not np.isfinite(x['final_objective']) for x in attempts):raise ValueError('three valid fixed starts required')
 best=max(x['final_objective'] for x in attempts);return min((x for x in attempts if best-x['final_objective']<=1e-10),key=lambda x:x['start'])

def canonicalize(theta):
 pi,P,mu,var=theta
 order=np.lexsort((np.arange(6),mu[:,1],mu[:,0]))
 return (pi[order].copy(),P[np.ix_(order,order)].copy(),mu[order].copy(),var[order].copy()),order

def fit_scaler(t,raw,fold):
 from datetime import datetime,timezone
 if fold not in (1,2,3):raise ValueError('unknown fold')
 start=1640995200000;end=int(datetime(2021+fold,8,1,tzinfo=timezone.utc).timestamp()*1000);cut=start+(end-start)*85//100
 t=np.asarray(t);raw=np.asarray(raw)
 if t.dtype!=np.int64 or t.ndim!=1 or raw.dtype!=np.float64 or raw.shape!=(len(t),2) or not np.isfinite(raw).all() or np.any(np.diff(t)<=0) or np.any(t%60000) or np.any(t>=1767225600000):raise ValueError('invalid scaler clock')
 mask=(t>=start)&(t<cut)
 if not np.any(mask):raise ValueError('empty unsupervised A-fit clock')
 mean=raw[mask].mean(axis=0);std=raw[mask].std(axis=0,ddof=0)
 if not np.isfinite(mean).all() or not np.isfinite(std).all() or np.any(std<=0):raise ValueError('degenerate emission normalization')
 return {'mean':mean,'std':std,'mask':mask,'cut_ms':cut,'start_ms':start,'end_ms':end}
