"""Aggregate-only public diagnostics; excludes individual account records."""
from collections import defaultdict
import numpy as np

def aggregate(diag):
 if diag.get('status')!='pass_post_lock_diagnostics' or diag.get('counts')!={'state_folds':3,'unique_banks':9,'expert_pairs':54,'routing_comparisons':54,'trade_comparisons':108,'accounts':108}:raise ValueError('incomplete diagnostic inventory')
 route=defaultdict(list)
 for r in diag['routing_room']:route[(r['fold'],r['arm'])].append(r)
 routing=[]
 for (fold,arm),rows in sorted(route.items()):
  if len(rows)!=9:raise ValueError('routing group size')
  item={'fold':fold,'arm':arm,'matched_paths':len(rows)}
  for field in ('eligible','p20','reachable','both_sides','threshold_only','actual_changed'):item[field+'_sum']=sum(int(r[field]) for r in rows)
  item['changed_over_reachable']=item['actual_changed_sum']/item['reachable_sum'] if item['reachable_sum'] else None;routing.append(item)
 groups=defaultdict(list)
 for r in diag['trade_matching']:groups[(r['fold'],r['comparison'])].append(r)
 matching=[]
 for (fold,comparison),rows in sorted(groups.items()):
  if len(rows)!=9:raise ValueError('matching group size')
  item={'fold':fold,'comparison':comparison,'matched_paths':len(rows)}
  for field in ('left_entries','right_entries','common_same','opposite','left_only','right_only'):item[field+'_sum']=sum(int(r[field]) for r in rows)
  matching.append(item)
 diversity=[]
 for i in range(1,5):
  for j in range(i+1,5):
   rows=[p for b in diag['expert_banks'] for p in b['pairs'] if p['expert_i']==i and p['expert_j']==j]
   if len(rows)!=9:raise ValueError('expert pair group size')
   item={'expert_i':i,'expert_j':j,'banks':len(rows)}
   for field in ('forecast_correlation','residual_correlation','direction_disagreement','action_disagreement','mean_absolute_difference'):
    values=[float(r[field]) for r in rows if r[field] is not None];item[field+'_mean']=float(np.mean(values)) if len(values)==len(rows) else None
   diversity.append(item)
 state=[]
 for fold in diag['states']:
  for block in fold['blocks']:
   state.append({'fold':fold['fold'],'block':block['block'],'rows':block['rows'],'reset_count':block['reset_count'],'mean_entropy':block['mean_entropy'],'mean_effective_state_count':block['mean_effective_state_count'],'occupancy':[{'state':r['state'],'occupancy_share':r['occupancy_share'],'argmax_share':r['argmax_share'],'low_A_fit_mass':r['low_A_fit_mass'],'absorbing_block':r['absorbing_block']} for r in block['states']]})
 return {'routing_aggregate.json':routing,'matching_aggregate.json':matching,'expert_diversity_aggregate.json':diversity,'state_support_aggregate.json':state}
