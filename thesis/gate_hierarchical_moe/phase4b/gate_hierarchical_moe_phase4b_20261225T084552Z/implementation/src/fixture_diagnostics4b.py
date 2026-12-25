"""Synthetic-only diagnostic aggregation using production trade reducers."""
from pathlib import Path
import numpy as np
import fixture_annual_lock4b as lock,linked4b,receipt4b,trade_diagnostics4b
from cross_keys import Key,CELLS,CONDITIONS,ARMS
from initial_stage_handlers4b import read
from score_stage4b import _store

def run(root,design_sha256,parent,*,guard,readonly=False):
 root=lock._root(root)
 if not callable(guard) or guard() is not True:raise RuntimeError('fixture guard required')
 evidence=lock.verify(root,design_sha256);data=read(root/lock.REL);records={r['key']:r for r in data['records']}
 if len(records)!=108:raise ValueError('synthetic lock inventory')
 summary={'matching_totals':[],'gate_stability':[],'reliability':[],'trade_summary':[],'expert_diversity':[],
          'prediction':[],'expert_prediction':[],'fit_diagnostics':[],'breakout_masks':[]}
 for f,e,g in CELLS:
  accounts={};clock=None
  for cond in CONDITIONS:
   for arm in ARMS:
    if guard() is not True:raise RuntimeError('fixture guard lost')
    k=Key(f,e,g,cond,arm);r=records[k.name]
    folder=(parent.parent/'cells'/k.upstream/'accounts'/k.policy.replace('|','_')) if k.inherited else (root/'accounts'/k.name)
    if receipt4b.sha(folder/'account.npz')!=r['account_sha256'] or receipt4b.sha(folder/'COMMIT.json')!=r['account_commit_sha256']:raise ValueError('fixture account changed')
    with np.load(folder/'account.npz',allow_pickle=False) as z:a={n:z[n].copy() for n in ('available','calls','orders','position','pending','scheduled','trades')}
    t=parent.evaluation(k).t
    if clock is None:clock=t
    elif not np.array_equal(clock,t):raise ValueError('synthetic common clock')
    score_path=root/'scores'/k.name/'score.json';v=read(score_path)
    stage=read(root/'receipts/stages/score'/(k.name+'.json'));rel=str(score_path.relative_to(root))
    if stage.get('scope')!='synthetic' or stage.get('step')!='score/'+k.name or stage.get('artifacts',{}).get(rel,{}).get('sha256')!=receipt4b.sha(score_path):raise ValueError('synthetic score stage')
    if v.get('status')!='pass_post_account_scoring' or v.get('annual_lock_sha256')!=evidence['sha256'] or v.get('key')!=k.name or v.get('bindings',{}).get('account_commit_sha256')!=r['account_commit_sha256'] or v.get('bindings',{}).get('forecast_commit_sha256')!=r['forecast_commit_sha256']:raise ValueError('synthetic score binding')
    for name in ('gate_stability','reliability','expert_diversity','prediction','expert_prediction'):summary[name].extend(v[name])
    meta={'fold':f,'e':e,'g':g,'condition':cond,'arm':arm,'scope':'synthetic-only'}
    summary['trade_summary'].append({**meta,**trade_diagnostics4b.summarize(t,a)})
    summary['breakout_masks'].append({**meta,'pass_counts':v['breakout_pass_counts'],'common_pass_count':v['common_breakout_pass_count'],'disagreement':v['breakout_mask_disagreement']})
    if k.inherited:
     # Uniform epoch-zero baseline is the defined generated control, not a
     # historical 4A fit. Its synthetic selection has no training history.
     summary['fit_diagnostics'].append({**meta,'best_epoch':0,'stopping_epoch':0,'history':[],'selection':'uniform synthetic baseline'})
    else:
     m=read(root/'models'/k.name/'COMMIT.json');history=m['history']
     summary['fit_diagnostics'].append({**meta,'best_epoch':m['best_epoch'],'stopping_epoch':m['final_epoch'],'history':history,'max_gradient_norm':max(row['gradient_norm_max'] for row in history),'max_saturation':max(row['saturation'] for row in history)})
    accounts[(cond,arm)]=a
  for left,right in ((('X1','A'),('X2','A')),(('X1','N'),('X2','N')),(('X1','A'),('X1','N')),(('X2','A'),('X2','N'))):
   summary['matching_totals'].append({'fold':f,'e':e,'g':g,'left':'|'.join(left),'right':'|'.join(right),'scope':'synthetic-only',**trade_diagnostics4b.compare(clock,accounts[left],accounts[right])})
 summary['prediction_summary']=summary['prediction']
 summary['feature_support']=[{'scope':'synthetic-only','expert_inputs':17,'X1_gate_inputs':13,'X2_gate_inputs':21,'B_fit_hits':8,'B_validation_hits':8,'C_hits':8,'E_origins_per_cell':20}]
 # Generated inherited controls are uniform mixtures, equivalent to fixed
 # weight only in this synthetic fixture. They are not 4A benchmark results.
 daily=np.empty((1096,3));ext=np.empty((3,3,5))
 for fold in (1,2,3):
  for i,seed in enumerate((42,43,44)):
   k=Key(fold,seed,seed,'X1','A');p=parent.parent/'cells'/k.upstream/'accounts'/k.policy.replace('|','_')/'account.npz'
   with np.load(p,allow_pickle=False) as z:daily[linked4b.PARTS[fold-1],i]=z['daily'];ext[fold-1,i]=z['extrema']
 metrics=linked4b.economics(daily,ext)
 summary['fixed_benchmark']=[{'upstream_seed':seed,'scope':'synthetic uniform mixture, not historical benchmark',**{name:(float(v[i]) if np.isfinite(v[i]) else None) for name,v in metrics.items()}} for i,seed in enumerate((42,43,44))]
 if len(summary['trade_summary'])!=108 or len(summary['matching_totals'])!=108 or len(summary['fit_diagnostics'])!=108:raise ValueError('synthetic diagnostic inventory')
 result={'status':'pass_post_account_diagnostics','scope':'synthetic-only','design_sha256':design_sha256,'annual_lock_sha256':evidence['sha256'],'counts':{'accounts':108,'matching_comparisons':108},**summary}
 target=root/'review/diagnostics/AGGREGATE.json';_store(target,result,readonly=readonly)
 return {'path':str(target.relative_to(root)),'sha256':receipt4b.sha(target),'result':result}
