"""Reconcile aggregate head, state, matching and availability inventories."""
import hashlib,json
from pathlib import Path
import scope6a
import production6a,store6a
from registry6a import POLICIES
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 design,config=production6a.configuration();folder=ROOT/'diagnostics/aggregate';binding=json.loads((folder/'binding.json').read_text());v=store6a.verify(folder,'phase6a_diagnostics','aggregate',binding);sf=ROOT/'diagnostics/state';sb=json.loads((sf/'binding.json').read_text());state=store6a.verify(sf,'phase6a_state_diagnostics','registered',sb)
 if v is None or v.get('status')!=scope6a.status('pass_aggregate_diagnostics') or len(v['cells'])!=9 or len(v['support_and_state'])!=3 or state is None or state.get('status')!=scope6a.status('pass_state_role_diagnostics') or len(state['rows'])!=15:raise ValueError('diagnostic inventory')
 for row in state['rows']:
  if row['stage'] not in ('A_fit_unsupervised','W','B_validation','C','E') or row['rows']<=0 or len(row['posterior_mass'])!=6 or abs(sum(row['posterior_mass'])-1)>1e-10 or len(row['effective_dates'])!=6:raise ValueError('state role summary')
 for summary in v['support_and_state']:
  if len(summary['experts'])!=6 or set(summary['diversity'])!=set(POLICIES) or any(len(summary['diversity'][p])!=15 for p in POLICIES):raise ValueError('expert diversity inventory')
 for cell in v['cells']:
  if len(cell['pairs'])!=7 or set(cell['ablations'])!=set(POLICIES) or set(cell['account_summaries'])!=set(POLICIES) or len(cell['availability_call_crosstab'])!=7:raise ValueError('cell inventory')
  for name,pair in cell['pairs'].items():
   if pair['left_fills']!=pair['common_same_side']+pair['simultaneous_opposite']+pair['left_only'] or pair['right_fills']!=pair['common_same_side']+pair['simultaneous_opposite']+pair['right_only']:raise ValueError('trade conservation')
   cross=cell['availability_call_crosstab'][name]
   if sum(sum(x.values()) for x in cross.values())!=cell['account_summaries']['G']['decision_count']:raise ValueError('availability crosstab')
  for policy in POLICIES:
   variants=cell['ablations'][policy];expected={'neutral','global_replacement'} if policy in ('H','S','P') else {'neutral'}
   if set(variants)!=expected:raise ValueError('ablation variant')
   for values in variants.values():
    if len(values)!=6:raise ValueError('ablation head count')
    for x in values:
     if x['unchanged']+x['entries_enabled']+x['calls_vetoed']+x['flips']!=x['origins'] or x['changed_dates'] is None or x['scored_hits']!=cell['screened_hits']:raise ValueError('ablation accounting')
 if set(v.get('dependence',{}))!={'P-G','P-GC'} or any(len(x['by_year'])!=3 or len(x['leave_one_year_out'])!=3 for x in v['dependence'].values()):raise ValueError('year dependence inventory')
 out={'status':scope6a.status('pass_all_registered_expert_and_trade_diagnostics'),'design_sha256':design,'aggregate_commit_sha256':sha(folder/'COMMIT.json'),'state_commit_sha256':sha(sf/'COMMIT.json'),'cells':9,'pairs_per_cell':7,'state_role_rows':15,'heads_per_ablation':6,'scope':'aggregate account matching and counterfactual raw-call diagnostics; no trade-level causal attribution'};store6a.put_once(ROOT/'receipts/DIAGNOSTICS_COMPLETENESS.json',store6a.encode(out));return out
