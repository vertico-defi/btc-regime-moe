"""Reproduce inherited Phase 5B T contrasts without generating a 5C account."""
import json,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import numpy as np
import numerics5c,parent_audit5c as auth,parent_accounts5c
def main():
 if not auth.guarded():raise RuntimeError('physical resource guard required')
 for fold in (1,2,3):
  x=json.loads((ROOT/'receipts'/f'PARENT_GRID_F{fold}.json').read_text())
  if x.get('status')!='pass_parent_grid_validation' or len(x['accounts'])!=6:raise ValueError('inherited grid validation missing')
 parent=auth.PARENT
 with np.load(parent/'numeric/canonical.npz',allow_pickle=False) as z:base=z['daily'].copy();selected=z['selected'].copy()
 if base.shape!=(1096,3,14) or not np.array_equal(selected,np.zeros(3,dtype=selected.dtype)):raise ValueError('canonical axes')
 panel=np.stack((base[:,:,0],base[:,:,0],base[:,:,10]),axis=2);loss=np.zeros_like(panel);counts=np.zeros((1096,3),dtype=np.int64);bound=(0,365,731,1096)
 for fold in (1,2,3):
  for seed in (42,43,44):
   key=f'fold{fold}_e{seed}_K6_p20';folder=parent/'numeric/ll01'/f'fold{fold}_e{seed}';_,_,p=parent_accounts5c.unit(folder,'LL01_daily',key)
   with np.load(p,allow_pickle=False) as z:values=z['loss_difference_sum'];n=z['count']
   sl=slice(bound[fold-1],bound[fold])
   if values.shape!=(bound[fold]-bound[fold-1],) or n.shape!=values.shape or np.any(n<0):raise ValueError('loss sufficient-statistic axes')
   loss[sl,seed-42,2]=values;counts[sl,seed-42]=n
 actual=numerics5c.inference(panel,loss,counts,auth.guarded)
 manifest=json.loads((parent/'review/REPORT_MANIFEST.json').read_text());source=parent/'review/tables/intervals.json'
 if auth.sha(source)!=manifest['sha256']['review/tables/intervals.json']:raise ValueError('parent interval table identity')
 ref=json.loads(source.read_text());checks=[]
 for L in (7,3,14):
  for metric,name in (('sharpe','SH01'),('log_loss','LL01')):
   a=next(x for x in actual if (x['window'],x['metric'],x['contrast'],x['block_days'])==('linked',metric,'T',L));b=next(x for x in ref if (x['contrast'],x['block_days'])==(name,L))
   for k in ('estimate','lower','upper'):
    if (a[k] is None)!=(b[k] is None) or (a[k] is not None and abs(a[k]-b[k])>1e-10):raise ValueError('inherited interval mismatch '+name+' '+str(L)+' '+k)
   if a['defined']!=b['valid'] or a['undefined']!=b['undefined']:raise ValueError('inherited bootstrap mask mismatch')
   checks.append({'metric':name,'block_days':L,'estimate':a['estimate'],'lower':a['lower'],'upper':a['upper'],'defined':a['defined']})
 for metric,want in (('sharpe',.4202546263568929),('log_loss',-.003124039281124803)):
  a=next(x for x in actual if (x['window'],x['metric'],x['contrast'],x['block_days'])==('2025',metric,'T',7))
  if a['estimate'] is None or abs(a['estimate']-want)>1e-10:raise ValueError('2025 inherited positive control '+metric)
 if not np.array_equal(counts[731:].sum(axis=0),[12905,12886,12887]):raise ValueError('2025 screened hit counts')
 result={'status':'pass_inherited_statistical_positive_controls','linked_checks':checks,'annual_2025_counts':counts[731:].sum(axis=0).tolist(),'bootstrap_draws_per_interval':5000,'limits':'Uses a temporary E1 alias solely to exercise the T comparison; no K6N output or account has been generated.'}
 p=ROOT/'receipts/POSITIVE_CONTROLS.json';fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(result,sort_keys=True),flush=True)
if __name__=='__main__':main()
