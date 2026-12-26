"""Purely pre-evaluation Phase 6A training inputs and registered estimators.

This component requires a verified frozen design and real guard. It has not yet
been connected to the required end-to-end scheduler or real-data pilot.
"""
import hashlib,json
from pathlib import Path
import numpy as np
import chronology6a,core6a,design6a,signals6a,store6a,scope6a
ROOT=Path(__file__).resolve().parents[2];B=scope6a.parent5b(ROOT);H=scope6a.parent5a(ROOT)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

def inputs(fold,guard):
 if fold not in (1,2,3) or guard() is not True:raise ValueError('fold or real resource guard')
 design=design6a.verify(ROOT);src=B/'labels'/f'fold{fold}.npz';label_rec=json.loads((B/'receipts'/f'training_labels_fold{fold}.json').read_text());end=chronology6a.partition(fold)['E'][0]
 if label_rec.get('E_outcomes_accessed') is not False or label_rec.get('output_sha256')!=sha(src):raise ValueError('training label binding')
 with np.load(src,allow_pickle=False) as z:t=z['timestamp'];observed=z['observed'];outcome=z['outcome'];masks={name:z[name] for name in ('A_fit','A_validation','B_fit','B_validation','C')}
 if np.any(t>=end) or np.any(t>=chronology6a.CUTOFF) or np.any(np.diff(t)<=0) or np.any(observed&~np.isin(outcome,[0,1,2])):raise ValueError('training labels cross role boundary')
 expected=chronology6a.cohorts(t,fold)
 if any(not np.array_equal(masks[n],expected[n]) for n in masks):raise ValueError('training purge mismatch')
 hit=observed&np.isin(outcome,[1,2]);states=H/'hmm'/f'fold{fold}'/'filtered.npz';marker=json.loads((H/'hmm'/f'fold{fold}'/'FILTERED.json').read_text())
 if marker['arrays_sha256']!=sha(states):raise ValueError('HMM changed')
 with np.load(states,allow_pickle=False) as z:qt=z['timestamp'];q=z['q']
 pos=np.searchsorted(qt,t)
 if np.any(pos>=len(qt)) or not np.array_equal(qt[pos],t) or q.shape!=(len(qt),6):raise ValueError('state alignment')
 parts=[];times=[];monthly=[]
 for year in range(2022,2022+fold):
  for month in range(1,13):
   if guard() is not True:raise RuntimeError('lost resource guard')
   key=f'{year:04d}-{month:02d}';p=B/'features'/f'{key}.npz';rec=json.loads((B/'receipts/features'/f'{key}.json').read_text())
   if rec.get('status')!='verified' or sha(p)!=rec['output_sha256']:raise ValueError('signal source '+key)
   with np.load(p,allow_pickle=False) as z:times.append(z['timestamp']);parts.append(z[f'signal_fold{fold}'])
   monthly.append(rec['output_sha256'])
 ts=np.concatenate(times);S=np.concatenate(parts);idx=np.searchsorted(ts,t)
 if np.any(idx>=len(ts)) or not np.array_equal(ts[idx],t) or np.any(ts>=end):raise ValueError('training signal alignment')
 S=S[idx];q=q[pos];scale,count=signals6a.scales(S,masks['A_fit']&hit);audit=json.loads((ROOT/'receipts/ORIGINAL_SCALES.json').read_text());records=[v for v in audit['records'] if v['fold']==fold]
 if len(records)!=6 or not np.array_equal(scale,np.array([v['scale'] for v in records])) or not np.array_equal(count,np.array([v['active_hits'] for v in records])):raise ValueError('scale identity')
 w=(masks['A_validation']|masks['B_fit'])&hit;c=masks['C']&hit
 support=json.loads((ROOT/'receipts/FIXTURE_INPUTS.json').read_text())['training_counts'][str(fold)] if scope6a.fixture(ROOT) else {'W':(15198,6050,23041)[fold-1],'C':(4893,2321,7237)[fold-1]}
 if int(w.sum())!=support['W'] or int(c.sum())!=support['C']:raise ValueError('training support mismatch')
 binding={'design_sha256':design,'fold':fold,'label_sha256':sha(src),'state_sha256':sha(states),'monthly_signal_sha256':monthly,'scale_audit_sha256':sha(ROOT/'receipts/ORIGINAL_SCALES.json'),'W_rows':int(w.sum()),'C_rows':int(c.sum()),'E_outcomes_accessed':False};return t,S,q,outcome,w,c,scale,count,binding

def fit_binding(fold,base,folder):
 """Verify sealed gains and the full C-clock G stream before alpha use."""
 gains_folder=folder/'gains';gains=store6a.verify(gains_folder,'phase6a_gains',f'fold{fold}',base)
 if gains is None:raise ValueError('sealed global and state gains required')
 cb={'design_sha256':base['design_sha256'],'fold':fold,'gains_commit_sha256':sha(gains_folder/'COMMIT.json'),'label_clock_source_sha256':base['label_sha256'],'monthly_signal_sha256':base['monthly_signal_sha256'],'scope':'full_C_clock_pre_alpha_no_outcome_selection'};cf=folder/'C_forecast';cdata=store6a.verify_arrays(cf,'phase6a_C_forecast',f'fold{fold}',cb)
 if cdata is None or set(cdata)!={'timestamp','global_probability'} or cdata['timestamp'].dtype!=np.int64 or cdata['global_probability'].shape!=cdata['timestamp'].shape or np.any(np.diff(cdata['timestamp'])<=0) or not np.isfinite(cdata['global_probability']).all():raise ValueError('sealed C forecast required')
 final=dict(base,gains_commit_sha256=sha(gains_folder/'COMMIT.json'),C_forecast_commit_sha256=sha(cf/'COMMIT.json'))
 return final,gains,cdata,cb

def fit(fold,guard,output_root,*,before_gain_write=None):
 """Seal gains, then full C forecasts, then alpha; no evaluation labels."""
 output_root=Path(output_root).resolve(strict=True)
 if output_root not in ((ROOT/'pilot/fits').resolve(),(ROOT/'fits').resolve()) and not scope6a.recovery(output_root):raise ValueError('unregistered fit output')
 t,S,q,y,w,c_hits,scale,count,base=inputs(fold,guard);key=f'fold{fold}';folder=output_root/key;gains_folder=folder/'gains';gains=store6a.verify(gains_folder,'phase6a_gains',key,base)
 if gains is None:
  x=np.clip(S[w]/scale,-3,3);target=(y[w]==1).astype(np.float64);bank=core6a.fit_bank(t[w],S[w],x,target,q[w],count>0);gains={'scale':scale.tolist(),'scale_active_hits':count.tolist(),'global':bank['global'].tolist(),'hard':bank['hard'].tolist(),'soft':bank['soft'].tolist(),'pooled':bank['pooled'].tolist(),'rho':bank['rho'].tolist(),'support_records':bank['records'],'fit_once_per_fold':True,'breakout_seed_dependency':False};store6a.commit(gains_folder,'phase6a_gains',key,base,gains,before_payload=before_gain_write);gains=store6a.verify(gains_folder,'phase6a_gains',key,base)
 if gains is None or gains.get('scale')!=scale.tolist() or gains.get('scale_active_hits')!=count.tolist():raise ValueError('gain commitment mismatch')
 c_all=chronology6a.cohorts(t,fold)['C'];cb={'design_sha256':base['design_sha256'],'fold':fold,'gains_commit_sha256':sha(gains_folder/'COMMIT.json'),'label_clock_source_sha256':base['label_sha256'],'monthly_signal_sha256':base['monthly_signal_sha256'],'scope':'full_C_clock_pre_alpha_no_outcome_selection'};cf=folder/'C_forecast';cdata=store6a.verify_arrays(cf,'phase6a_C_forecast',key,cb)
 if cdata is None:
  _,probability=core6a.global_heads(S[c_all],scale,np.asarray(gains['global']));data={'timestamp':t[c_all],'global_probability':probability};store6a.commit_arrays(cf,'phase6a_C_forecast',key,cb,data,compress=True);cdata=store6a.verify_arrays(cf,'phase6a_C_forecast',key,cb)
 if cdata is None or not np.array_equal(cdata['timestamp'],t[c_all]):raise ValueError('C forecast clock mismatch')
 binding,checked,cdata,_=fit_binding(fold,base,folder);prior=store6a.verify(folder,'phase6a_fit',key,binding)
 if prior is not None:
  if prior.get('fit_once_per_fold') is not True or prior.get('breakout_seed_dependency') is not False or any(prior[k]!=gains[k] for k in gains):raise ValueError('committed fit identity mismatch')
  return prior
 alpha=core6a.alpha(cdata['global_probability'][c_hits[c_all]],(y[c_hits]==1).astype(np.float64));payload=dict(gains,alpha=alpha);store6a.commit(folder,'phase6a_fit',key,binding,payload);prior=store6a.verify(folder,'phase6a_fit',key,binding)
 if prior!=payload:raise ValueError('fit recovery mismatch')
 return prior
