"""Causal chunk filtering with verified posterior continuity and immutable commits."""
import json,os,tempfile,uuid
from pathlib import Path
import numpy as np
import hmm5a,hmmfit5a

def chunks(root,fold,t,z,theta,library,design_sha,model_sha,guard,chunk_size=65536,event=lambda v:None):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('filter requires resource guard')
 if fold not in (1,2,3) or type(chunk_size) is not int or chunk_size<1:raise ValueError('invalid filter registration')
 design=root/'DESIGN_FROZEN.json'
 if design.is_symlink() or not design.is_file() or hmmfit5a.sha(design)!=design_sha:raise ValueError('sealed design required')
 if not isinstance(model_sha,str) or len(model_sha)!=64:raise ValueError('invalid model fingerprint')
 t,z,theta=hmm5a.validate(t,z,theta)
 from datetime import datetime,timezone
 upper=int(datetime(2023+fold,1,1,tzinfo=timezone.utc).timestamp()*1000)
 if t[0]<1640995200000 or t[-1]>=upper or t[-1]>=1767225600000:raise ValueError('HMM filter outside registered fold clock')
 fingerprint=hmmfit5a.array_sha(t,z,*theta);folder=root/'hmm'/f'fold{fold}'/'filter_chunks';folder.mkdir(mode=0o700,parents=True,exist_ok=True)
 prev_sha=None;previous=None;last=None;outputs=[]
 for number,start in enumerate(range(0,len(t),chunk_size)):
  if guard() is not True:raise RuntimeError('guard lost')
  end=min(start+chunk_size,len(t));path=folder/f'chunk_{number:05d}.npz';marker=folder/f'chunk_{number:05d}.json'
  expected={'fold':fold,'number':number,'start':start,'end':end,'design_sha256':design_sha,'model_sha256':model_sha,'input_sha256':fingerprint,'previous_sha256':prev_sha}
  if marker.exists():
   if marker.is_symlink() or path.is_symlink():raise ValueError('unsafe filter artifact')
   meta=json.loads(marker.read_text())
   if any(meta.get(k)!=v for k,v in expected.items()) or meta.get('arrays_sha256')!=hmmfit5a.sha(path):raise ValueError('filter chunk binding mismatch')
   with np.load(path,allow_pickle=False) as x:
    q=x['q'].copy();scores=x['scores'].copy();reset=x['reset'].copy();tt=x['timestamp'].copy()
   expected_reset=np.r_[start==0 or int(t[start])-int(t[start-1])!=60000,np.diff(t[start:end])!=60000]
   if not np.array_equal(tt,t[start:end]) or q.dtype!=np.float64 or q.shape!=(end-start,6) or scores.dtype!=np.float64 or scores.shape!=(end-start,) or reset.dtype!=np.bool_ or reset.shape!=(end-start,) or not np.array_equal(reset,expected_reset) or not np.isfinite(q).all() or not np.isfinite(scores).all() or np.any((q<0)|(q>1)) or np.max(abs(q.sum(1)-1))>1e-12:raise ValueError('invalid stored filter output')
  else:
   q,scores,reset=hmm5a.forward(t[start:end],z[start:end],theta,library,previous=previous,last_timestamp=last)
   if path.is_symlink():raise ValueError('unsafe uncommitted filter data')
   if path.exists():os.rename(path,path.with_name(path.name+'.interrupted.'+uuid.uuid4().hex))
   fd,tmp=tempfile.mkstemp(dir=folder,prefix='.chunk-',suffix='.npz')
   try:
    with os.fdopen(fd,'wb') as f:np.savez(f,timestamp=t[start:end],q=q,scores=scores,reset=reset);f.flush();os.fsync(f.fileno())
    os.link(tmp,path)
   finally:Path(tmp).unlink(missing_ok=True)
   meta=dict(expected,arrays_sha256=hmmfit5a.sha(path));hmmfit5a._write_once(marker,(json.dumps(meta,sort_keys=True)+'\n').encode())
  previous=q[-1].copy();last=int(t[end-1]);prev_sha=hmmfit5a.sha(marker);outputs.append(path)
  event({'phase':'hmm_filter','fold':fold,'chunk':number,'rows':end,'total':len(t)})
 return {'fold':fold,'chunks':len(outputs),'rows':len(t),'last_commit_sha256':prev_sha,'input_sha256':fingerprint,'paths':[str(p.relative_to(root)) for p in outputs]}
