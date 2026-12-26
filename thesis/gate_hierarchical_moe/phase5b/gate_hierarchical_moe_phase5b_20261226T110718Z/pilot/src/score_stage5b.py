"""Post-lock E scoring; no historical outcomes are opened on import."""
from datetime import datetime,timezone
from pathlib import Path
import json
import numpy as np
from scipy.special import expit,logit
import annual_lock5b,fit_stage5b,models5b,scoring5b,store5b,training5b
from registry5b import Key

def metrics(b,p,slope,outcome,observed,masks):
 b=np.asarray(b);p=np.asarray(p);y=np.asarray(outcome);obs=np.asarray(observed)
 if b.ndim!=1 or p.shape!=b.shape or y.shape!=b.shape or obs.shape!=b.shape or obs.dtype!=np.bool_ or not np.isfinite(b).all() or not np.isfinite(p).all() or np.any((b<0)|(b>1)|(p<0)|(p>1)) or not np.isin(y[obs],[0,1,2]).all() or not np.isfinite(slope) or slope<=0:raise ValueError('invalid post-lock scoring inputs')
 adjusted=expit(float(slope)*logit(np.clip(p,1e-12,1-1e-12)));adjusted[p==.5]=.5
 result=[]
 for name,mask in masks.items():
  mask=np.asarray(mask)
  if mask.dtype!=np.bool_ or mask.shape!=b.shape:raise ValueError('invalid scoring subset')
  known=mask&obs;hit=known&np.isin(y,(1,2));direction=(y[hit]==1).astype(np.int8);joint_y=np.where(y[known]==1,0,np.where(y[known]==2,1,2))
  for version,q in (('raw',p),('C_adjusted',adjusted)):
   result.append({'subset':name,'version':version,'eligible':int(mask.sum()),'unknown':int(np.count_nonzero(mask&~obs)),'observed':int(known.sum()),'observed_hits':int(hit.sum()),'direction':scoring5b.binary(q[hit],direction),'breakout':scoring5b.breakout(b[known],np.isin(y[known],(1,2)).astype(np.int8)),'joint':scoring5b.joint(b[known],q[known],joint_y)})
 return result

def ll_daily(timestamp,lo,days,b,k6,single,outcome,observed):
 t=np.asarray(timestamp);y=np.asarray(outcome);obs=np.asarray(observed);b=np.asarray(b);a=np.asarray(k6);z=np.asarray(single)
 if t.dtype!=np.int64 or any(v.shape!=t.shape for v in (b,a,z,y,obs)) or obs.dtype!=np.bool_ or np.any((t<lo)|(t>=lo+days*86400000)) or not np.isfinite(b).all() or not np.isfinite(a).all() or not np.isfinite(z).all() or np.any((b<0)|(b>1)|(a<0)|(a>1)|(z<0)|(z>1)) or not np.isin(y[obs],[0,1,2]).all():raise ValueError('invalid LL01 inputs')
 use=obs&np.isin(y,(1,2))&(b>=.2);hit=(y[use]==1).astype(float);aa=np.clip(a[use],1e-12,1-1e-12);zz=np.clip(z[use],1e-12,1-1e-12)
 loss=lambda x:-(hit*np.log(x)+(1-hit)*np.log1p(-x))
 day=((t[use]-lo)//86400000).astype(int);return {'loss_difference_sum':np.bincount(day,weights=loss(aa)-loss(zz),minlength=days),'count':np.bincount(day,minlength=days).astype(np.int64)}

class ScoreStages:
 def __init__(self,root,guard,fits,forecasts,parent,key_factory):
  self.root=Path(root).resolve(strict=True);self.guard=guard;self.fits=fits;self.forecasts=forecasts;self.parent=parent;self.key_factory=key_factory;self.cached=None;self.forecast_cache=None
 def _fold(self,fold):
  if self.guard() is not True:raise RuntimeError('lost resource guard')
  if self.cached and self.cached[0]==fold:
   if fit_stage5b.bytes_sha(self.root/annual_lock5b.REL)!=self.cached[1]['sha256']:raise ValueError('annual lock changed during scoring')
   return self.cached[1:]
  evidence=annual_lock5b.verify(self.root,self.fits.design_sha,self.guard)
  byseed={}
  for seed in (42,43,44):
   key=self.key_factory(fold,seed,seed,'X1','A');E=self.parent.evaluation(key);byseed[seed]=(E.t.copy(),E.b.copy())
  t=byseed[42][0]
  if any(not np.array_equal(t,x[0]) for x in byseed.values()):raise ValueError('seed clock mismatch')
  year=2022+fold;lo=int(datetime(year,1,1,tzinfo=timezone.utc).timestamp()*1000);end=int(datetime(year+1,1,1,tzinfo=timezone.utc).timestamp()*1000)
  if end>training5b.STOP or np.any((t<lo)|(t>=end)):raise ValueError('reserved or invalid evaluation clock')
  # This is the only access to E outcome labels, immediately after lock verification.
  labels=self.parent.labels(t,lo,end,end);ts=np.asarray(labels['timestamp']);pos=np.searchsorted(t,ts)
  if ts.dtype!=np.int64 or not np.array_equal(ts,t[t+training5b.PURGE<end]) or np.any(pos>=len(t)) or not np.array_equal(t[pos],ts):raise ValueError('E label clock mismatch')
  self.parent._label_unchanged();self.cached=(fold,evidence,byseed,labels,pos,lo,end)
  return self.cached[1:]
 def _legacy(self,key,t,b):
  import receipt5b
  if receipt5b._scope(self.root)=='synthetic':return self.parent.legacy(key,t,b)
  parent=self.root.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';stem=f'fold{key.fold}_seed{key.seed}';folder=parent/'forecasts'/stem;commit=json.loads((folder/'COMMIT.json').read_text());audit=json.loads((self.root/'receipts/legacy'/f'{key.name}.json').read_text())
  if fit_stage5b.bytes_sha(folder/'COMMIT.json')!=audit['forecast_commit_sha256'] or fit_stage5b.bytes_sha(folder/'E.npz')!=commit['E_sha256'] or fit_stage5b.bytes_sha(folder/'calibration.json')!=commit['calibration_sha256']:raise ValueError('legacy scoring source changed')
  with np.load(folder/'E.npz',allow_pickle=False) as z:
   if not np.array_equal(z['timestamp'],t) or not np.array_equal(z['B'],b):raise ValueError('legacy scoring clock')
   p=z['p_X1_F' if key.policy=='OP' else 'p_X3_F'].copy()
  cal=json.loads((folder/'calibration.json').read_text())['records']['X1|F' if key.policy=='OP' else 'X3|F']
  if cal.get('intercept')!=0 or not np.isfinite(cal.get('slope',np.nan)) or cal['slope']<=0:raise ValueError('legacy scoring calibration')
  return p,float(cal['slope']),fit_stage5b.bytes_sha(folder/'COMMIT.json')
 def run(self,key):
  if not isinstance(key,Key) or self.guard() is not True:raise ValueError('registered guarded scoring key required')
  self.fits._verify_design();evidence,byseed,labels,pos,lo,end=self._fold(key.fold);t,b=byseed[key.seed];obs=np.asarray(labels['observed']);y=np.asarray(labels['outcome'])
  if key.inherited:p,slope,forecast_sha=self._legacy(key,t,b);account=self.root/'receipts/legacy'/f'{key.name}.json'
  else:
   marker=self.root/'forecasts'/f'fold{key.fold}_e{key.seed}'/'COMMIT.json';ident=(key.fold,key.seed)
   if self.forecast_cache is None or self.forecast_cache[0]!=ident:
    stream=self.forecasts.run(*ident);self.forecast_cache=(ident,stream,fit_stage5b.bytes_sha(marker))
   stream=self.forecast_cache[1];forecast_sha=fit_stage5b.bytes_sha(marker)
   if forecast_sha!=self.forecast_cache[2]:raise ValueError('cached scoring forecast changed')
   p=stream['policies'][:,models5b.POLICIES.index(key.policy)];slope=self.fits.calibration(key.fold,key.policy)['slope'];account=self.root/'accounts'/key.name/'COMMIT.json'
  common=np.ones(len(t),dtype=bool)
  for _,v in byseed.values():common &= v>=.2
  masks={'all':np.ones(len(pos),dtype=bool),'own_p20':b[pos]>=.2,'common_p20':common[pos]}
  value={'status':'pass_post_account_scoring','key':key.name,'scope':'retrospective_scoring_only','unique_unscreened_new_bank':bool(not key.inherited and key.seed==42),'rows':metrics(b[pos],p[pos],slope,y,obs,masks),'C_slope':float(slope)}
  binding={'design_sha256':self.fits.design_sha,'annual_lock_sha256':evidence['sha256'],'forecast_commit_sha256':forecast_sha,'account_evidence_sha256':fit_stage5b.bytes_sha(account),'label_prefix_sha256':labels['prefix_sha256'],'label_prefix_bytes':labels['prefix_bytes'],'key':key.name}
  folder=self.root/'scores'/key.name;prior=store5b.verify(folder,'score',key.name,binding)
  if prior is None:
   if self.guard() is not True:raise RuntimeError('lost resource guard')
   store5b.commit(folder,'score',key.name,binding,value);prior=store5b.verify(folder,'score',key.name,binding)
  if prior!=value:raise ValueError('scoring reconstruction mismatch')
  if key.policy=='K6':
   single=stream['selected'];suff=ll_daily(t[pos],lo,(end-lo)//86400000,b[pos],p[pos],single[pos],y,obs);target=self.root/'numeric/ll01'/f'fold{key.fold}_e{key.seed}'
   old=store5b.verify_arrays(target,'LL01_daily',key.name,binding)
   if old is None:store5b.commit_arrays(target,'LL01_daily',key.name,binding,suff,compress=True);old=store5b.verify_arrays(target,'LL01_daily',key.name,binding)
   if set(old)!=set(suff) or any(not np.array_equal(old[k],suff[k]) for k in suff):raise ValueError('LL01 sufficient statistics changed')
  return value
