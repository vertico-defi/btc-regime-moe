"""Post-lock causal state occupancy and effective-date summaries by fold and role."""
import hashlib,json
from pathlib import Path
import scope6a
import numpy as np
import chronology6a,production6a,store6a
ROOT=Path(__file__).resolve().parents[2];H=scope6a.parent5a(ROOT)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for x in iter(lambda:f.read(1048576),b''):h.update(x)
 return h.hexdigest()
def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 design,config=production6a.configuration();lock=ROOT/'receipts/ACCOUNT_LOCK.json';v=json.loads(lock.read_text())
 if v.get('status')!=scope6a.status('pass_all_45_accounts_locked') or v.get('design_sha256')!=design:raise ValueError('account lock required')
 binding={'design_sha256':design,'config_sha256':config,'account_lock_sha256':sha(lock)};target=ROOT/'diagnostics/state';prior=store6a.verify(target,'phase6a_state_diagnostics','registered',binding)
 if prior is not None:return prior
 rows=[];emissions=[]
 for fold in (1,2,3):
  if guard() is not True:raise RuntimeError('lost resource guard')
  source=H/'hmm'/f'fold{fold}'/'filtered.npz';marker=json.loads((source.parent/'FILTERED.json').read_text())
  if marker['arrays_sha256']!=sha(source):raise ValueError('HMM commitment')
  selection=source.parent/'SELECTED.json';selected=json.loads(selection.read_text());parameters=source.parent/'selected.npz'
  if marker.get('model_sha256')!=sha(selection) or selected.get('parameters_sha256')!=sha(parameters):raise ValueError('HMM selected emission commitment')
  with np.load(parameters,allow_pickle=False) as z:mu=z['mu'];var=z['var'];mean=z['mean'];std=z['std']
  if mu.shape!=(6,2) or var.shape!=(6,2) or mean.shape!=(2,) or std.shape!=(2,) or not np.isfinite(mu).all() or not np.isfinite(var).all() or np.any(var<=0) or not np.isfinite(mean).all() or not np.isfinite(std).all() or np.any(std<=0):raise ValueError('invalid fitted HMM emissions')
  emissions.append({'fold':fold,'features':['log_volatility','ten_minute_signed_standardized_displacement'],'state_mean_original_units':(mu*std+mean).tolist(),'state_std_original_units':(np.sqrt(var)*std).tolist(),'state_mean_standardized':mu.tolist(),'state_variance_standardized':var.tolist(),'selected_parameters_sha256':sha(parameters),'interpretation':'state identities are fold-specific; no cross-fold relabeling'})
  with np.load(source,allow_pickle=False) as z:t=z['timestamp'];q=z['q']
  ranges=chronology6a.partition(fold);m=chronology6a.cohorts(t,fold);a_lo,a_hi=ranges['A_fit'];m['A_fit_unsupervised']=(t>=a_lo)&(t<a_hi)
  for stage in ('A_fit_unsupervised','W','B_validation','C','E'):
   select=m[stage];tt=t[select];v=q[select]
   if len(v)==0:raise ValueError('empty state diagnostic stage')
   dom=np.argmax(v,axis=1);contiguous=np.diff(tt)==60000;switches=int(np.count_nonzero((dom[1:]!=dom[:-1])&contiguous));unique,inv=np.unique(tt//86400000,return_inverse=True);date_mass=np.zeros((len(unique),6),dtype=np.float64)
   for k in range(6):date_mass[:,k]=np.bincount(inv,weights=v[:,k],minlength=len(unique))
   total=np.sum(v,axis=0);sq=np.sum(date_mass*date_mass,axis=0);eff=np.divide(total*total,sq,out=np.zeros(6),where=sq>0)
   with np.errstate(divide='ignore',invalid='ignore'):entropy=-np.sum(np.where(v>0,v*np.log(v),0.),axis=1)
   rows.append({'fold':fold,'stage':stage,'rows':len(v),'dates':len(unique),'posterior_mass':np.mean(v,axis=0).tolist(),'dominant_mass_mean':float(np.mean(np.max(v,axis=1))),'entropy_mean':float(np.mean(entropy)),'dominant_state_counts':np.bincount(dom,minlength=6).tolist(),'contiguous_switches':switches,'contiguous_transitions':int(np.count_nonzero(contiguous)),'effective_dates':eff.tolist()})
  print(json.dumps({'stage':'state_occupancy','fold':fold,'roles':5}),flush=True)
 out={'status':scope6a.status('pass_state_role_diagnostics'),'rows':rows,'emissions':emissions,'scope':'filtered posterior states only; chronological stage masks and contiguous transitions'};store6a.commit(target,'phase6a_state_diagnostics','registered',binding,out);return store6a.verify(target,'phase6a_state_diagnostics','registered',binding)
