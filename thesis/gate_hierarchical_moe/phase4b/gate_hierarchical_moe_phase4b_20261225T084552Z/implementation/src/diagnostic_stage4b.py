"""Receipt-bound, post-account aggregate diagnostics for Phase 4B.

No raw observations, fills, per-minute predictions or user data are exported by
this module. Account state is loaded privately and discarded after each cell.
A separate scheduler stage must bind the resulting JSON to predecessor receipts.
"""
import json
from pathlib import Path
import numpy as np
import annual_lock4b,trade_diagnostics4b,linked4b,paired4b
from cross_keys import Key,CELLS,CONDITIONS,ARMS
from receipt4b import PROTOCOL,sha,_scope
from score_stage4b import _store

def _read(p):
 p=Path(p)
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing diagnostic dependency '+str(p))
 return json.loads(p.read_bytes())

def _account_paths(root,key):
 if key.inherited:
  parent=root.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z'
  account=parent/'cells'/key.upstream/'accounts'/key.policy.replace('|','_')
  forecast=parent/'forecasts'/key.upstream
 else:
  account=root/'accounts'/key.name;forecast=root/'forecasts'/key.name
 return account,forecast

def _verified_inputs(root,key,locked):
 account,forecast=_account_paths(root,key);am=account/'COMMIT.json';fm=forecast/'COMMIT.json'
 if sha(am)!=locked['account_commit_sha256'] or sha(fm)!=locked['forecast_commit_sha256']:raise ValueError('diagnostic commit mismatch '+key.name)
 a=_read(am);f=_read(fm);ap=account/'account.npz'
 if sha(ap)!=locked['account_sha256'] or sha(ap)!=a['sha256']:raise ValueError('diagnostic account data mismatch '+key.name)
 fp=forecast/('E.npz' if key.inherited else 'forecast.npz');want=f['E_sha256' if key.inherited else 'forecast_sha256']
 if sha(fp)!=want:raise ValueError('diagnostic clock data mismatch '+key.name)
 with np.load(fp,allow_pickle=False) as z:t=z['timestamp']
 with np.load(ap,allow_pickle=False) as z:
  result={name:z[name] for name in ('available','calls','orders','position','pending','scheduled','trades')}
 return t,result

def _score(root,key,locked,lock_sha,design_sha):
 rel='scores/'+key.name+'/score.json';path=root/rel;rp=root/'receipts/stages/score'/(key.name+'.json')
 rec=_read(rp);actual=sha(path);item=rec.get('artifacts',{}).get(rel,{})
 if (rec.get('schema')!='phase4b-stage-receipt-v1' or rec.get('scope')!=_scope(root)
     or rec.get('protocol_sha256')!=PROTOCOL or rec.get('step')!='score/'+key.name
     or item!={'sha256':actual,'bytes':path.stat().st_size}):raise ValueError('score stage receipt invalid '+key.name)
 score=_read(path);bindings=score.get('bindings',{})
 if (score.get('status')!='pass_post_account_scoring' or score.get('key')!=key.name
     or score.get('design_sha256')!=design_sha or score.get('annual_lock_sha256')!=lock_sha
     or bindings.get('forecast_commit_sha256')!=locked['forecast_commit_sha256']
     or bindings.get('account_commit_sha256')!=locked['account_commit_sha256']):raise ValueError('score identity mismatch '+key.name)
 return score

def _fit_record(root,key,locked):
 if key.inherited:
  parent=root.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z'
  fm=parent/'forecasts'/key.upstream/'COMMIT.json';forecast=_read(fm)
  marker=parent/'models'/key.upstream/key.condition/key.arm/'COMMIT.json'
  if sha(fm)!=locked['forecast_commit_sha256'] or sha(marker)!=forecast['spec']['model_commits'][key.condition+'|'+key.arm]:raise ValueError('inherited model commit mismatch')
 else:
  fm=root/'forecasts'/key.name/'COMMIT.json';forecast=_read(fm);marker=root/'models'/key.name/'COMMIT.json'
  if sha(fm)!=locked['forecast_commit_sha256'] or sha(marker)!=forecast['spec']['model_commit_sha256']:raise ValueError('new model commit mismatch')
 model=_read(marker);history=model['history'];best=model['best_epoch'];final=model['final_epoch']
 if model['status']!='selected' or not 1<=best<=final==len(history) or not history:raise ValueError('invalid model history')
 last=history[-1];selected=history[best-1]
 return {'fold':key.fold,'e':key.e,'g':key.g,'condition':key.condition,'arm':key.arm,
         'best_epoch':best,'stopping_epoch':final,'cap_hit':bool(model.get('cap_hit',final==300)),
         'best_training_loss':selected['train_loss'],'best_validation_loss':selected['validation_loss'],
         'final_training_loss':last['train_loss'],'final_validation_loss':last['validation_loss'],
         'max_gradient_norm':max(row['gradient_norm_max'] for row in history),
         'max_saturation':max(row['saturation'] for row in history),
         'history':history,'model_commit_sha256':sha(marker)}

def _feature_support(root):
 parent=root.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';science=_read(parent/'SCIENCE_COMPLETE.json')
 if sha(parent/'SCIENCE_COMPLETE.json')!=annual_lock4b.SCIENCE_SHA:raise ValueError('parent science changed')
 source=[]
 for name in ('feature_summary.json','supervised_support.json'):
  path=parent/name
  if sha(path)!=science['files'][name]:raise ValueError('feature support receipt changed')
  source.append(_read(path))
 design=_read(parent/'DESIGN_FROZEN.json')
 if sha(parent/'DESIGN_FROZEN.json')!=annual_lock4b.PARENT_DESIGN:raise ValueError('parent design changed')
 return [{'feature_dictionary':design['feature_dictionary'],'feature_summary':source[0],
          'supervised_support':source[1]['records'],'source_design_sha256':annual_lock4b.PARENT_DESIGN}]

def _fixed_benchmark(root):
 parent=root.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';science=_read(parent/'SCIENCE_COMPLETE.json')
 if sha(parent/'SCIENCE_COMPLETE.json')!=annual_lock4b.SCIENCE_SHA:raise ValueError('parent science changed')
 daily=np.empty((1096,3),dtype=np.float64);ext=np.empty((3,3,5),dtype=np.float64)
 for fold in (1,2,3):
  for i,seed in enumerate((42,43,44)):
   cell=parent/f'cells/fold{fold}_seed{seed}';cp=cell/'COMMIT.json';cm=_read(cp)
   if sha(cp)!=science['files'][str(cp.relative_to(parent))]:raise ValueError('fixed benchmark cell changed')
   path=cell/'accounts/X1_F_p20';mp=path/'COMMIT.json';m=_read(mp);npz=path/'account.npz'
   if sha(mp)!=cm['accounts']['X1|F|p20'] or m['status']!='pass' or m['pilot'] is not False or sha(npz)!=m['sha256']:raise ValueError('fixed benchmark changed')
   with np.load(npz,allow_pickle=False) as z:
    daily[linked4b.PARTS[fold-1],i]=z['daily'];ext[fold-1,i]=z['extrema']
 metrics=linked4b.economics(daily,ext);rows=[]
 for i,seed in enumerate((42,43,44)):
  rows.append({'upstream_seed':seed,'condition':'X1','arm':'F','screen':'p20',
               'note':'one linked inherited benchmark per upstream seed; not repeated over gate seeds',
               **{name:(float(v[i]) if np.isfinite(v[i]) else None) for name,v in metrics.items()}})
 return rows

def run(root,design_sha256,*,guard,readonly=False):
 if not callable(guard) or guard() is not True:raise RuntimeError('verified guard required')
 root=Path(root).resolve(strict=True);evidence=annual_lock4b.verify(root,design_sha256)
 lock=_read(root/annual_lock4b.ATTESTATION);records={r['key']:r for r in lock['records']}
 if len(records)!=108:raise ValueError('annual lock inventory')
 summary={'matching_totals':[],'gate_stability':[],'reliability':[],'trade_summary':[],'expert_diversity':[],
          'prediction':[],'expert_prediction':[],'breakout_masks':[],'fit_diagnostics':[]}
 for fold,e,g in CELLS:
  if guard() is not True:raise RuntimeError('guard lost during diagnostics')
  accounts={};clock=None
  for cond in CONDITIONS:
   for arm in ARMS:
    key=Key(fold,e,g,cond,arm);locked=records[key.name]
    t,account=_verified_inputs(root,key,locked)
    if clock is None:clock=t
    elif not np.array_equal(clock,t):raise ValueError('cell clock mismatch')
    score=_score(root,key,locked,evidence['sha256'],design_sha256)
    for name in ('gate_stability','reliability','expert_diversity','prediction','expert_prediction'):
     if not isinstance(score.get(name),list):raise ValueError('missing scored diagnostic '+name)
     summary[name].extend(score[name])
    meta={'fold':fold,'e':e,'g':g,'condition':cond,'arm':arm}
    summary['trade_summary'].append({**meta,**trade_diagnostics4b.summarize(t,account)})
    summary['fit_diagnostics'].append(_fit_record(root,key,locked))
    summary['breakout_masks'].append({**meta,'pass_counts':score['breakout_pass_counts'],
       'common_pass_count':score['common_breakout_pass_count'],'disagreement':score['breakout_mask_disagreement']})
    accounts[(cond,arm)]=account
  for left,right in ((('X1','A'),('X2','A')),(('X1','N'),('X2','N')),
                     (('X1','A'),('X1','N')),(('X2','A'),('X2','N'))):
   summary['matching_totals'].append({'fold':fold,'e':e,'g':g,'left':'|'.join(left),'right':'|'.join(right),
                                       **trade_diagnostics4b.compare(clock,accounts[left],accounts[right])})
 if (len(summary['trade_summary'])!=108 or len(summary['matching_totals'])!=108
     or not summary['gate_stability'] or not summary['expert_diversity'] or not summary['reliability']):
  raise ValueError('diagnostic inventory incomplete')
 summary['prediction_summary']=summary['prediction']
 summary['feature_support']=_feature_support(root)
 summary['fixed_benchmark']=_fixed_benchmark(root)
 result={'status':'pass_post_account_diagnostics','design_sha256':design_sha256,
         'annual_lock_sha256':evidence['sha256'],'counts':{'accounts':108,'matching_comparisons':108},
         'scope':'aggregate-only; labels and individual records remain private',**summary}
 target=root/'review/diagnostics/AGGREGATE.json'
 if target.resolve()!=target or root not in target.parents:raise ValueError('unsafe diagnostic output')
 _store(target,result,readonly=readonly)
 return {'path':str(target.relative_to(root)),'sha256':sha(target),'result':result}
