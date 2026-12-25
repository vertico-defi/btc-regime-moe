"""Locked E-period aggregate scoring and gate diagnostics.

No E outcome is opened until the complete annual-account attestation has been
re-verified.  The caller supplies only authenticated upstream forecasts, frozen
calibration and the authenticated bounded 4A first-hit reader and scorer.  The
result never affects training, thresholds, or trading and stores no individual
predictions or labels.  This module performs no scientific data load on import.
"""
from datetime import datetime,timezone
import hashlib,json,os,tempfile
from pathlib import Path
import numpy as np
from scipy.special import expit,logit
from keys5a import Key,SEEDS

STOP=1767225600000
PURGE=600200

def _sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for x in iter(lambda:f.read(1048576),b''):h.update(x)
 return h.hexdigest()

def _store(path, data, *, readonly=False):
 payload=(json.dumps(data,sort_keys=True,allow_nan=False)+'\n').encode()
 if path.exists():
  if path.is_symlink() or path.read_bytes()!=payload:raise ValueError('conflicting committed score')
  return
 if readonly:raise ValueError('missing committed score during read-only verification')
 path.parent.mkdir(parents=True,mode=0o700,exist_ok=True)
 fd,tmp=tempfile.mkstemp(prefix='.score-',dir=path.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(payload);f.flush();os.fsync(f.fileno())
  os.link(tmp,path)
  d=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
  try:os.fsync(d)
  finally:os.close(d)
 finally:os.unlink(tmp)

def _corr(a,b):
 if len(a)<2 or np.ptp(a)==0 or np.ptp(b)==0:return None
 v=float(np.corrcoef(a,b)[0,1]);return v if np.isfinite(v) else None

def _gate(w,mask):
 a=w[mask]
 if not len(a):return {'rows':0,'mean_weights':None,'mean_max_weight':None,'mean_entropy':None,'mean_effective_experts':None}
 entropy=-np.sum(np.where(a>0,a*np.log(np.maximum(a,1e-300)),0),axis=1)
 return {'rows':len(a),'mean_weights':np.mean(a,axis=0).tolist(),
         'mean_max_weight':float(np.mean(np.max(a,axis=1))),
         'mean_entropy':float(np.mean(entropy)),
         'mean_effective_experts':float(np.mean(np.exp(entropy)))}

def run(root,key,E,prediction,*,slope,b_by_seed,best_epoch,design_sha256,
        bindings,labels_reader,scorer,guard,lock_verify=None,readonly=False):
 """Score one verified key after all 108 annual accounts have passed.

 `E` is an authenticated input_bridge.Evaluation; `prediction` is the
 authenticated forecast mapping; `b_by_seed` maps the three upstream seeds
 to authenticated Evaluation objects with exact time and breakout arrays. `labels_reader` and
 `scorer` must come from code authenticated against the parent manifest.
 `bindings` must identify model/forecast, calibration, upstream and annual
 artifacts by digest. `lock_verify` is injectable only for isolated tests;
 production passes no override and uses annual_lock4b.verify directly.
 """
 if not callable(guard) or guard() is not True:raise RuntimeError('verified guard required')
 if not isinstance(key,Key) or not isinstance(best_epoch,int):raise ValueError('invalid scoring key or selected epoch')
 if best_epoch<1:
  from receipt5a import _scope
  root_path=Path(root).resolve(strict=True);production=(Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase5a_20261225T152253Z').resolve(strict=True)
  if best_epoch!=0 or production/'tmp' not in root_path.parents or _scope(root_path)!='synthetic':raise ValueError('invalid scoring key or selected epoch')
 if not isinstance(design_sha256,str) or len(design_sha256)!=64 or any(c not in '0123456789abcdef' for c in design_sha256):raise ValueError('invalid design hash')
 if not isinstance(bindings,dict) or not bindings or any(not isinstance(v,str) or len(v)!=64 or any(c not in '0123456789abcdef' for c in v) for v in bindings.values()):raise ValueError('scoring bindings must be SHA-256 digests')
 if not {'forecast_commit_sha256','account_commit_sha256'}.issubset(bindings):raise ValueError('scoring requires account and forecast commit bindings')
 if not np.isfinite(slope) or slope<=0:raise ValueError('invalid C-only slope')
 t=np.asarray(E.t);b=np.asarray(E.b);P=np.asarray(E.P);w=np.asarray(prediction['weights']);p=np.asarray(prediction['p'])
 n=len(t);lo=int(datetime(key.year,1,1,tzinfo=timezone.utc).timestamp()*1000);end=int(datetime(key.year+1,1,1,tzinfo=timezone.utc).timestamp()*1000)
 if end>STOP or t.dtype!=np.int64 or t.shape!=(n,) or not n or np.any(np.diff(t)<=0) or t[0]<lo or t[-1]>=end:raise ValueError('invalid or reserved E clock')
 for arr,shape in ((b,(n,)),(p,(n,)),(P,(n,4)),(w,(n,4))):
  if arr.dtype!=np.float64 or arr.shape!=shape or not np.isfinite(arr).all() or np.any((arr<0)|(arr>1)):raise ValueError('invalid forecast array')
 if not np.array_equal(prediction['timestamp'],t) or not np.array_equal(prediction['B'],b) or not np.array_equal(np.sum(P*w,axis=1),p) or not np.allclose(w.sum(axis=1),1,atol=1e-12,rtol=0):raise ValueError('forecast reconstruction')
 if set(b_by_seed)!=set(SEEDS):raise ValueError('missing breakout seed masks')
 breakout={}
 for seed,source in b_by_seed.items():
  if not hasattr(source,'t') or not hasattr(source,'b') or not np.array_equal(np.asarray(source.t),t):raise ValueError('common breakout timestamp mismatch')
  a=np.asarray(source.b)
  if a.dtype!=np.float64 or a.shape!=(n,) or not np.isfinite(a).all() or np.any((a<0)|(a>1)):raise ValueError('invalid common breakout stream')
  if seed==key.e and not np.array_equal(a,b):raise ValueError('upstream breakout binding')
  breakout[seed]=a
 # This must remain immediately before opening any E labels. Production does
 # not permit a user-configurable alternate verification path. An isolated
 # fixture may supply its own validator for its own synthetic account set.
 if lock_verify is not None:
  from receipt5a import _scope
  root_path=Path(root).resolve(strict=True)
  production=(Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase5a_20261225T152253Z').resolve(strict=True)
  if production/'tmp' not in root_path.parents or _scope(root_path)!='synthetic' or not callable(lock_verify):raise ValueError('test lock overrides forbidden in production')
  evidence=lock_verify(root_path,design_sha256)
 else:
  from annual_lock5a import verify
  evidence=verify(root,design_sha256,guard)
 if not isinstance(evidence,dict) or evidence.get('design_sha256')!=design_sha256 or evidence.get('counts')!={'accounts':108,'inherited':54,'new':54,'daily':39456} or not isinstance(evidence.get('sha256'),str) or len(evidence['sha256'])!=64:raise ValueError('annual account lock did not verify')
 labels=labels_reader(t,lo,end,end)
 ts=np.asarray(labels['timestamp']);pos=np.searchsorted(t,ts)
 if ts.dtype!=np.int64 or not np.array_equal(ts,t[t+PURGE<end]) or np.any(pos>=n) or not np.array_equal(t[pos],ts):raise ValueError('scoring label clock')
 y=np.asarray(labels['outcome']);obs=np.asarray(labels['observed'])
 if y.shape!=ts.shape or obs.shape!=ts.shape or obs.dtype!=np.bool_ or not np.isin(y[obs],[0,1,2]).all():raise ValueError('scoring labels')
 bb=b[pos];raw=p[pos];adj=expit(float(slope)*logit(np.clip(raw,1e-12,1-1e-12)));adj[raw==.5]=.5
 common=np.ones(n,dtype=bool)
 for values in breakout.values():common &= values>=.20
 subsets={'all':np.ones(len(pos),dtype=bool),'own_p20':bb>=.20,'all_upstream_p20':common[pos]}
 rows=[];reliability=[]
 for screen,mask in subsets.items():
  for version,q in (('raw',raw),('C_adjusted',adj)):
   stats,bins=scorer(bb,q,y,obs,subset=mask,cutoff=.20)
   rows.append({'fold':key.fold,'e':key.e,'g':key.g,'condition':key.condition,'arm':key.arm,'screen':screen,'version':version,**stats})
   for item in bins:
    if item['kind']=='direction' and item['count']:
     reliability.append({'fold':key.fold,'e':key.e,'g':key.g,'condition':key.condition,'arm':key.arm,'screen':screen,'version':version,'bin':item['bin'],'count':item['count'],'mean_probability':item['mean_probability'],'observed_rate':item['observed_fraction']})
 expert_prediction=[]
 for i in range(4):
  for screen,mask in subsets.items():
   stats,_=scorer(bb,P[pos,i],y,obs,subset=mask,cutoff=.20)
   expert_prediction.append({'fold':key.fold,'e':key.e,'g':key.g,'condition':key.condition,'arm':key.arm,'expert':i+1,'screen':screen,**stats})
 hit=obs & np.isin(y,[1,2]);target=(y[hit]==1).astype(float);pp=P[pos][hit]
 diversity=[]
 for i in range(4):
  for j in range(i+1,4):
   diversity.append({'fold':key.fold,'e':key.e,'g':key.g,'condition':key.condition,'arm':key.arm,'expert_i':i+1,'expert_j':j+1,'hits':int(hit.sum()),'forecast_correlation':_corr(pp[:,i],pp[:,j]),'residual_correlation':_corr(target-pp[:,i],target-pp[:,j]),'direction_disagreement':float(np.mean((pp[:,i]>.5)!=(pp[:,j]>.5))) if len(target) else None})
 gates=[]
 for screen,mask in (('all',np.ones(n,bool)),('own_p20',b>=.2),('all_upstream_p20',common)):
  gates.append({'fold':key.fold,'e':key.e,'g':key.g,'condition':key.condition,'arm':key.arm,'screen':screen,'best_epoch':best_epoch,**_gate(w,mask)})
 result={'status':'pass_post_account_scoring','key':key.name,'design_sha256':design_sha256,'bindings':bindings,'annual_lock_verified':True,'annual_lock_sha256':evidence['sha256'],'label_prefix_sha256':labels.get('prefix_sha256'),'label_prefix_bytes':labels.get('prefix_bytes'),'C_slope':float(slope),'prediction':rows,'expert_prediction':expert_prediction,'reliability':reliability,'expert_diversity':diversity,'gate_stability':gates,'breakout_pass_counts':{str(seed):int(np.count_nonzero(np.asarray(arr)>=.2)) for seed,arr in breakout.items()},'common_breakout_pass_count':int(common.sum()),'breakout_mask_disagreement':{str(a)+'_'+str(b0):int(np.count_nonzero((breakout[a]>=.2)!=(breakout[b0]>=.2))) for a in SEEDS for b0 in SEEDS if a<b0},'limitations':'Scoring is retrospective, conditional on frozen forecasts and unavailable to model fitting or trading.'}
 root=Path(root).resolve(strict=True);target=root/'scores'/key.name/'score.json'
 if target.resolve()!=target or root not in target.parents:raise ValueError('unsafe scoring path')
 _store(target,result,readonly=readonly)
 return {'path':str(target.relative_to(root)),'sha256':_sha(target),'result':result}
