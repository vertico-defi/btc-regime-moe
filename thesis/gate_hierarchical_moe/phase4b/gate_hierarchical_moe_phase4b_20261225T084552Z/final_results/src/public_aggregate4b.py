"""Convert private per-key diagnostics to publication-safe aggregate tables.

Seed/fold/account identifiers and per-account rows never appear in these
outputs. Counts are descriptive sums across overlapping paths, not new dates.
"""
import math
from collections import defaultdict

def _groups(rows,keys):
 out=defaultdict(list)
 for r in rows:out[tuple(r[k] for k in keys)].append(r)
 return sorted(out.items())
def _weighted(rows,field,weight):
 vals=[(float(r[field]),float(r[weight])) for r in rows if r.get(field) is not None and r.get(weight,0)>0]
 if not vals:return None
 if any(not math.isfinite(x) or not math.isfinite(w) for x,w in vals):raise ValueError('invalid aggregate value')
 return sum(x*w for x,w in vals)/sum(w for _,w in vals)
def _sum(rows,name):return sum(int(r.get(name,0)) for r in rows)
def aggregate(diag):
 result={}
 gates=[]
 for k,rows in _groups(diag['gate_stability'],('condition','arm','screen')):
  record=dict(zip(('condition','arm','screen'),k));record.update(records=len(rows),rows=_sum(rows,'rows'))
  for n in ('mean_max_weight','mean_entropy','mean_effective_experts'):record[n]=_weighted(rows,n,'rows')
  record['selected_epoch_mean']=sum(r['best_epoch'] for r in rows)/len(rows)
  gates.append(record)
 result['gate_stability_aggregate.json']=gates
 rel=[]
 for k,rows in _groups(diag['reliability'],('condition','arm','screen','version','bin')):
  v=dict(zip(('condition','arm','screen','version','bin'),k));v.update(count=_sum(rows,'count'),mean_probability=_weighted(rows,'mean_probability','count'),observed_rate=_weighted(rows,'observed_rate','count'));rel.append(v)
 result['reliability_aggregate.json']=rel
 trade=[]
 for k,rows in _groups(diag['trade_summary'],('condition','arm')):
  v=dict(zip(('condition','arm'),k));v['annual_path_records']=len(rows)
  for n in ('decision_count','eligible_count','long_calls','short_calls','neutral_calls','submitted','fills','cancelled','blocked_nonzero_calls','long_position_observations','short_position_observations','flat_position_observations','holding_ms_sum'):v[n]=_sum(rows,n)
  v['exit_counts']={reason:sum(int(r['exit_counts'][reason]) for r in rows) for reason in ('hit','timeout','gap')}
  v['exit_log_wealth']={reason:sum(float(r['exit_log_wealth'][reason]) for r in rows) for reason in ('hit','timeout','gap')}
  trade.append(v)
 result['trading_aggregate.json']=trade
 match=[]
 for k,rows in _groups(diag['matching_totals'],('left','right')):
  v=dict(zip(('left','right'),k));v['paired_annual_records']=len(rows)
  for n in ('left_entries','right_entries','common_same','opposite','left_only','right_only'):v[n]=_sum(rows,n)
  for name in ('left_only_other_state','right_only_other_state'):
   if all(isinstance(r.get(name),dict) for r in rows):
    fields=set().union(*(r[name].keys() for r in rows));v[name]={field:sum(int(r[name].get(field,0)) for r in rows) for field in sorted(fields)}
  if v['left_entries']!=v['common_same']+v['opposite']+v['left_only'] or v['right_entries']!=v['common_same']+v['opposite']+v['right_only']:raise ValueError('aggregate matching conservation')
  match.append(v)
 result['matching_aggregate.json']=match
 diversity=[]
 for k,rows in _groups(diag['expert_diversity'],('condition','arm','expert_i','expert_j')):
  v=dict(zip(('condition','arm','expert_i','expert_j'),k));v['records']=len(rows);v['hits']=_sum(rows,'hits')
  for n in ('forecast_correlation','residual_correlation','direction_disagreement'):v[n]=_weighted(rows,n,'hits')
  diversity.append(v)
 result['expert_diversity_aggregate.json']=diversity
 for source,keys,output in (('prediction_summary',('condition','arm','screen','version'),'prediction_aggregate.json'),('expert_prediction',('condition','arm','expert','screen'),'expert_prediction_aggregate.json')):
  aggregate_rows=[]
  for k,rows in _groups(diag[source],keys):
   v=dict(zip(keys,k));v['records']=len(rows)
   for n in ('eligible','observed','censored','hits','upper','lower','ties','non_tie','tp','fp','fn','tn','selective_calls','selective_tp','selective_fp','selective_fn','selective_tn'):v[n]=_sum(rows,n)
   for n,weight in (('direction_log_loss','hits'),('direction_brier','hits'),('joint_log_loss','observed'),('joint_brier','observed'),('breakout_log_loss','observed'),('breakout_brier','observed')):v[n]=_weighted(rows,n,weight)
   tp,fp,fn,tn=(v[x] for x in ('tp','fp','fn','tn'));v['accuracy']=(tp+tn)/(tp+tn+fp+fn) if tp+tn+fp+fn else None;v['precision_upper']=tp/(tp+fp) if tp+fp else None;v['recall_upper']=tp/(tp+fn) if tp+fn else None;v['F1_upper']=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None
   aggregate_rows.append(v)
  result[output]=aggregate_rows
 benchmark=diag.get('fixed_benchmark',[])
 if benchmark:
  v={'paths':len(benchmark),'condition':'X1','arm':'F','screen':'p20','note':'One linked path per upstream seed; not repeated across gate seeds.'}
  for n in ('gross_return','sharpe','max_drawdown','turnover'):
   vals=[r.get(n) for r in benchmark];v['mean_'+n]=sum(vals)/len(vals) if all(x is not None and math.isfinite(x) for x in vals) else None
  result['fixed_benchmark_aggregate.json']=[v]
 masks=diag.get('breakout_masks',[])
 if masks:
  # Exactly one record per fold carries the three upstream streams and their
  # common mask; avoid counting the same stream once per gate/condition/arm.
  chosen=[r for r in masks if r['e']==42 and r['g']==42 and r['condition']=='X1' and r['arm']=='A']
  if len(chosen)!=3 or {r['fold'] for r in chosen}!={1,2,3}:raise ValueError('breakout mask aggregate identity')
  result['breakout_aggregate.json']=[{'year':2022+r['fold'],'pass_counts':r['pass_counts'],'common_pass_count':r['common_pass_count'],'disagreement':r['disagreement']} for r in chosen]
 return result
