"""One fixed six-state HMM and causal filter per authenticated fold."""
import json,os,tempfile,uuid
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import hmm5a,hmmfit5a,hmmfilter5a

def _npz_once(path,arrays):
 path=Path(path);path.parent.mkdir(parents=True,mode=0o700,exist_ok=True)
 if path.is_symlink():raise ValueError('unsafe HMM artifact')
 if path.exists():os.rename(path,path.with_name(path.name+'.interrupted.'+uuid.uuid4().hex))
 fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.pending-',suffix='.npz')
 try:
  with os.fdopen(fd,'wb') as f:np.savez(f,**arrays);f.flush();os.fsync(f.fileno())
  os.link(tmp,path)
 finally:Path(tmp).unlink(missing_ok=True)

def run(root,fold,library,design_sha,guard,event=lambda v:None):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('HMM stage requires resource guard')
 design=root/'DESIGN_FROZEN.json'
 if design.is_symlink() or not design.is_file() or hmmfit5a.sha(design)!=design_sha:raise ValueError('missing sealed design')
 d=json.loads(design.read_text())
 if d.get('status')!='frozen_complete' or d.get('pipeline_integrated') is not True:raise ValueError('complete pipeline freeze required')
 if fold not in (1,2,3):raise ValueError('invalid fold')
 receipt=json.loads((root/'receipts/hmm_clock_join.json').read_text());source=root/'data/hmm_emissions.npz'
 if hmmfit5a.sha(source)!=receipt['output_sha256']:raise ValueError('common HMM clock changed')
 with np.load(source,allow_pickle=False) as x:t=x['timestamp'];raw=x['raw']
 end=int(datetime(2023+fold,1,1,tzinfo=timezone.utc).timestamp()*1000);mask=t<end;t=t[mask];raw=raw[mask]
 scaler=hmmfit5a.fit_scaler(t,raw,fold);fit_t=t[scaler['mask']];fit_z=np.ascontiguousarray((raw[scaler['mask']]-scaler['mean'])/scaler['std']);z=np.ascontiguousarray((raw-scaler['mean'])/scaler['std'])
 folder=root/'hmm'/f'fold{fold}';folder.mkdir(mode=0o700,parents=True,exist_ok=True);selection=folder/'SELECTED.json';params=folder/'selected.npz'
 attempts=[];theta_by_start={}
 for r in range(3):
  attempt,theta=hmmfit5a.fit_start(root,fold,r,fit_t,fit_z,library,design_sha,guard,event);attempts.append(attempt);theta_by_start[r]=theta
 chosen=hmmfit5a.select(attempts);original=theta_by_start[chosen['start']];canonical,order=hmmfit5a.canonicalize(original)
 n=min(2048,len(fit_t));q,s,_=hmm5a.forward(fit_t[:n],fit_z[:n],original,library);qc,sc,_=hmm5a.forward(fit_t[:n],fit_z[:n],canonical,library)
 if not np.allclose(qc,q[:,order],rtol=0,atol=1e-10) or not np.allclose(sc,s,rtol=0,atol=1e-10):raise ValueError('HMM relabelling changed likelihood or posterior')
 # An independent Python reference checks the same fixed parameters on a
 # bounded real prefix; no production posterior uses the reference smoother.
 text=(root/'PROTOCOL.md').read_text();appendix=text.split('## Appendix A.',1)[1].split('```python',1)[1].split('```',1)[0];reference={};exec(compile(appendix,'authenticated protocol Appendix A','exec'),reference)
 sample=min(256,len(fit_t));qr,sr,rr=reference['forward'](fit_t[:sample],fit_z[:sample],canonical);qa,sa,ra=hmm5a.forward(fit_t[:sample],fit_z[:sample],canonical,library)
 if not np.array_equal(rr,ra) or not np.allclose(qr,qa,rtol=0,atol=1e-10) or not np.allclose(sr,sa,rtol=0,atol=1e-10):raise ValueError('independent real-prefix HMM reference mismatch')
 altered=fit_z[:sample].copy();middle=sample//2;altered[middle:]+=0.5;qb,_,_=hmm5a.forward(fit_t[:sample],altered,canonical,library)
 if not np.array_equal(qa[:middle],qb[:middle]):raise ValueError('future emission changed earlier posterior')
 if selection.exists():
  meta=json.loads(selection.read_text())
  if selection.is_symlink() or meta['design_sha256']!=design_sha or meta['source_sha256']!=receipt['output_sha256'] or meta['attempts']!=attempts or hmmfit5a.sha(params)!=meta['parameters_sha256']:raise ValueError('selected HMM receipt changed')
  with np.load(params,allow_pickle=False) as x:
   expected={'pi':canonical[0],'P':canonical[1],'mu':canonical[2],'var':canonical[3],'mean':scaler['mean'],'std':scaler['std'],'permutation':order}
   if set(x.files)!=set(expected) or any(not np.array_equal(x[n],v) for n,v in expected.items()):raise ValueError('selected HMM parameters do not match selected attempt')
 else:
  _npz_once(params,{'pi':canonical[0],'P':canonical[1],'mu':canonical[2],'var':canonical[3],'mean':scaler['mean'],'std':scaler['std'],'permutation':order})
  meta={'status':'selected','fold':fold,'design_sha256':design_sha,'source_sha256':receipt['output_sha256'],'fit_rows':len(fit_t),'A_fit_cut':scaler['cut_ms'],'attempts':attempts,'selected_start':chosen['start'],'permutation':order.tolist(),'parameters_sha256':hmmfit5a.sha(params),'selection_rule':'maximum J; ties within 1e-10 choose smallest start','reference_prefix_rows':sample,'reference_max_q_error':float(np.max(np.abs(qr-qa))),'reference_max_score_error':float(np.max(np.abs(sr-sa))),'future_perturbation_prefix_unchanged':True}
  hmmfit5a._write_once(selection,(json.dumps(meta,sort_keys=True,allow_nan=False)+'\n').encode())
 model_sha=hmmfit5a.sha(selection);info=hmmfilter5a.chunks(root,fold,t,z,canonical,library,design_sha,model_sha,guard,event=event)
 marker=folder/'FILTERED.json';merged=folder/'filtered.npz'
 if marker.exists():
  m=json.loads(marker.read_text())
  if marker.is_symlink() or m['filter']!=info or m['arrays_sha256']!=hmmfit5a.sha(merged):raise ValueError('filter commitment changed')
 else:
  blocks=[];resets=[];scores=[]
  for rel in info['paths']:
   with np.load(root/rel,allow_pickle=False) as x:blocks.append(x['q'].copy());resets.append(x['reset'].copy());scores.append(x['scores'].copy())
  q=np.concatenate(blocks);reset=np.concatenate(resets);score=np.concatenate(scores)
  if q.shape!=(len(t),6) or reset.shape!=(len(t),) or score.shape!=(len(t),) or not np.array_equal(reset,np.r_[True,np.diff(t)!=60000]):raise ValueError('filtered output clock')
  _npz_once(merged,{'timestamp':t,'q':q,'reset':reset,'scores':score});m={'status':'pass_causal_filter','fold':fold,'design_sha256':design_sha,'model_sha256':model_sha,'filter':info,'arrays_sha256':hmmfit5a.sha(merged)}
  hmmfit5a._write_once(marker,(json.dumps(m,sort_keys=True,allow_nan=False)+'\n').encode())
 return {'selected':str(selection.relative_to(root)),'selected_sha256':model_sha,'filtered':str(marker.relative_to(root)),'filtered_sha256':hmmfit5a.sha(marker)}
