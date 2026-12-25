"""Aggregate feature drift and selected-model histories after account commitment."""
import json,os
import numpy as np
from inputs4a import ROOT
from feature_stage4a import sha,atomic
from training4a import design
from evaluation4a import _cell


def run():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('post-account diagnostics require guard')
 _,dh=design()
 for fold in (1,2,3):
  for seed in (42,43,44):_cell(fold,seed,dh)
 features=[];correlations=[]
 for year in (2022,2023,2024,2025):
  data=[]
  for month in range(1,13):
   name=f'{year}-{month:02}';path=ROOT/'features'/f'{name}.npz';receipt=json.loads((ROOT/'features'/f'{name}.json').read_text())
   if sha(path)!=receipt['sha256']:raise ValueError('feature input changed')
   with np.load(path,allow_pickle=False) as z:data.append(np.column_stack((z['U'],z['L'])))
  arr=np.concatenate(data)
  if arr.ndim!=2 or arr.shape[1]!=16 or not np.isfinite(arr).all():raise ValueError('invalid feature drift input')
  q=np.quantile(arr,[.01,.1,.5,.9,.99],axis=0)
  for i in range(16):
   for j in range(i+1,16):
    value=None if np.ptp(arr[:,i])==0 or np.ptp(arr[:,j])==0 else float(np.corrcoef(arr[:,i],arr[:,j])[0,1])
    correlations.append({'year':year,'feature_i':('u'+str(i+1) if i<8 else 'l'+str(i-7)),'feature_j':('u'+str(j+1) if j<8 else 'l'+str(j-7)),'correlation':value if value is None or np.isfinite(value) else None})
  for i in range(16):features.append({'year':year,'feature':('u'+str(i+1) if i<8 else 'l'+str(i-7)),'rows':len(arr),'mean':float(arr[:,i].mean()),'sd':float(arr[:,i].std()),'min':float(arr[:,i].min()),'max':float(arr[:,i].max()),'q01':float(q[0,i]),'q10':float(q[1,i]),'q50':float(q[2,i]),'q90':float(q[3,i]),'q99':float(q[4,i])})
  print('FEATURE_DIAGNOSTICS',year,len(arr),flush=True)
 coverage=[];auth=json.loads((ROOT/'extraction_authentication.json').read_text())
 for entry in auth['months_receipts']:
  month=entry['month'];p=ROOT/'l1_projection'/f'{month}.receipt.json'
  if sha(p)!=entry['receipt_sha256']:raise ValueError('source coverage receipt changed')
  d=json.loads(p.read_text());coverage.append({'month':month,**d['counts']})
 models=[]
 for fold in (1,2,3):
  for seed in (42,43,44):
   for cond,names in [('X0',('E1','E2','E3','E4','A','N')),('X1',('E1','E2','E3','E4','A','N')),('X2',('A','N')),('X3',('E1','E2','E3','E4','A','N'))]:
    for name in names:
     p=ROOT/f'models/fold{fold}_seed{seed}/{cond}/{name}/COMMIT.json';d=json.loads(p.read_text())
     if d['status']!='selected' or sha(p.parent/'selected.npz')!=d['selected_sha256'] or d['ident']['design']!=dh:raise ValueError('model diagnostic source mismatch')
     hist=d['history'];best=d['best_epoch'];final=d['final_epoch']
     if len(hist)!=final or not 1<=best<=final:raise ValueError('model training history mismatch')
     models.append({'fold':fold,'seed':seed,'condition':cond,'model':name,'best_epoch':best,'final_epoch':final,'cap_hit':final==300,'selected_validation_loss':hist[best-1]['validation_loss'],'final_training_loss':hist[-1]['train_loss'],'final_validation_loss':hist[-1]['validation_loss'],'max_gradient_norm':max(q['gradient_norm_max'] for q in hist)})
 if len(models)!=180 or len(features)!=64 or len(coverage)!=49:raise ValueError('diagnostic key count')
 feature={'status':'pass','design_sha256':dh,'features':features,'correlations':correlations,'coverage':coverage,'note':'Quantiles are post-account descriptive summaries; L1 is top-of-book, not event-level flow.'}
 model={'status':'pass','design_sha256':dh,'models':models}
 atomic('review/diagnostics/feature_diagnostics.json',feature);atomic('review/diagnostics/model_diagnostics.json',model)
 paths=['review/diagnostics/feature_diagnostics.json','review/diagnostics/model_diagnostics.json'];cells=[f'cells/fold{fold}_seed{seed}/COMMIT.json' for fold in (1,2,3) for seed in (42,43,44)]
 atomic('review/diagnostics/postdiagnostics_COMMIT.json',{'status':'pass_intermediate','design_sha256':dh,'files':{name:sha(ROOT/name) for name in paths},'cells':{name:sha(ROOT/name) for name in cells}})
 return feature,model
