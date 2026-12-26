"""Generate one seed-independent E directional stream per fold, after fit seal."""
import hashlib,json
from pathlib import Path
import numpy as np
import chronology6a,core6a,design6a,store6a,training6a,scope6a
ROOT=Path(__file__).resolve().parents[2];B=scope6a.parent5b(ROOT);H=scope6a.parent5a(ROOT)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

def generate(fold,guard,fit_root,output_root,*,before_write=None):
 if fold not in (1,2,3) or guard() is not True:raise ValueError('fold or real resource guard')
 fit_root=Path(fit_root).resolve(strict=True);output_root=Path(output_root).resolve(strict=True)
 if (fit_root not in ((ROOT/'pilot/fits').resolve(),(ROOT/'fits').resolve()) and not scope6a.recovery(fit_root)) or (output_root not in ((ROOT/'pilot/forecasts').resolve(),(ROOT/'forecasts').resolve()) and not scope6a.recovery(output_root)):raise ValueError('unregistered output root')
 design=design6a.verify(ROOT);_,_,_,_,_,_,scale,_,binding=training6a.inputs(fold,guard);folder=fit_root/f'fold{fold}';binding,_,_,_=training6a.fit_binding(fold,binding,folder);fit=store6a.verify(folder,'phase6a_fit',f'fold{fold}',binding)
 if fit is None or fit.get('fit_once_per_fold') is not True:raise ValueError('sealed fold fit required')
 year=2022+fold;times=[];signal=[];months=[]
 for month in range(1,13):
  if guard() is not True:raise RuntimeError('lost resource guard')
  key=f'{year:04d}-{month:02d}';path=B/'features'/f'{key}.npz';r=json.loads((B/'receipts/features'/f'{key}.json').read_text())
  if r.get('status')!='verified' or sha(path)!=r['output_sha256']:raise ValueError('feature binding '+key)
  with np.load(path,allow_pickle=False) as z:times.append(z['timestamp']);signal.append(z[f'signal_fold{fold}'])
  months.append(r['output_sha256'])
 t=np.concatenate(times);S=np.concatenate(signal);lo,end=chronology6a.partition(fold)['E']
 if not len(t) or np.any((t<lo)|(t>=end)|(t>=chronology6a.CUTOFF)) or np.any(np.diff(t)<=0) or S.shape!=(len(t),6):raise ValueError('E clock')
 path=H/'hmm'/f'fold{fold}'/'filtered.npz';marker=json.loads((H/'hmm'/f'fold{fold}'/'FILTERED.json').read_text())
 if sha(path)!=marker['arrays_sha256']:raise ValueError('filtered states changed')
 with np.load(path,allow_pickle=False) as z:qt=z['timestamp'];q=z['q']
 pos=np.searchsorted(qt,t)
 if np.any(pos>=len(qt)) or not np.array_equal(qt[pos],t):raise ValueError('E state alignment')
 q=q[pos];target=output_root/f'fold{fold}';commit_binding={'design_sha256':design,'fold':fold,'fit_commit_sha256':sha(folder/'COMMIT.json'),'state_sha256':sha(path),'monthly_signal_sha256':months,'E_outcomes_accessed':False,'policy_order':['G','GC','H','S','P']};prior=store6a.verify_arrays(target,'phase6a_forecast',f'fold{fold}',commit_binding)
 if prior is not None:
  if set(prior)!={'timestamp','heads','probabilities'} or not np.array_equal(prior['timestamp'],t) or prior['heads'].shape!=(len(t),4,6) or prior['probabilities'].shape!=(len(t),5):raise ValueError('committed forecast identity mismatch')
  return prior
 g=np.asarray(fit['global']);hG,pG=core6a.global_heads(S,scale,g);all_heads=np.empty((len(t),4,6));all_heads[:,0]=hG;p=np.empty((len(t),5));p[:,0]=pG;p[:,1]=core6a.shrink(pG,float(fit['alpha']['alpha']))
 for k,name in enumerate(('hard','soft','pooled')):
  if guard() is not True:raise RuntimeError('lost resource guard')
  heads,score=core6a.predict_batched(S,scale,q,np.asarray(fit[name]));all_heads[:,k+1]=heads;p[:,k+2]=score
 if not np.isfinite(p).all() or np.any((p<0)|(p>1)) or not np.array_equal(p[np.all(S==0,axis=1)],np.full((int(np.count_nonzero(np.all(S==0,axis=1))),5),.5)):raise ValueError('invalid forecast probabilities')
 arrays={'timestamp':t,'heads':all_heads,'probabilities':p};store6a.commit_arrays(target,'phase6a_forecast',f'fold{fold}',commit_binding,arrays,compress=True,before_payload=before_write);prior=store6a.verify_arrays(target,'phase6a_forecast',f'fold{fold}',commit_binding)
 if set(prior)!=set(arrays) or any(not np.array_equal(prior[k],arrays[k]) for k in arrays):raise ValueError('forecast recovery mismatch')
 return prior
