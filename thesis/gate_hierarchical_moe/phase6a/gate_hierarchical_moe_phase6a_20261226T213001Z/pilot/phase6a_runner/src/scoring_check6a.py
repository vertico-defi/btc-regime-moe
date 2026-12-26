"""Reconcile all registered aggregate scoring cohorts against locked totals."""
import hashlib,json
from pathlib import Path
import scope6a
import numpy as np
import production6a,store6a
from registry6a import POLICIES
ROOT=Path(__file__).resolve().parents[2];PARTS=(slice(0,365),slice(365,731),slice(731,1096))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 design,config=production6a.configuration();folder=ROOT/'analysis/predictive_detail';binding=json.loads((folder/'binding.json').read_text());v=store6a.verify(folder,'phase6a_predictive_detail','registered',binding);score=json.loads((ROOT/'receipts/SCORING_VERIFIED.json').read_text());sf=ROOT/'numeric/scoring';sb=json.loads((sf/'binding.json').read_text());arr=store6a.verify_arrays(sf,'phase6a_scoring','scoring',sb)
 if v is None or v.get('status')!=scope6a.status('pass_predictive_cohorts') or len(v['cells'])!=9 or arr is None or binding.get('design_sha256')!=design:raise ValueError('predictive evidence missing')
 for cell in v['cells']:
  fold=cell['fold'];seed=cell['seed'];base=next(x for x in score['cells'] if x['fold']==fold and x['seed']==seed);scopes=cell['mixture_scopes']
  if set(scopes)!={'all_observed_hits','screened_hits','all_three_screens'} or len(cell['head_active_slices'])!=60 or set(cell['directional_classification'])!=set(POLICIES):raise ValueError('cohort inventory')
  for i,name in enumerate(POLICIES):
   x=scopes['screened_hits'][i];d=cell['directional_classification'][name];n=int(arr['hit_count'][PARTS[fold-1],seed-42].sum())
   if x['count']!=base['screened_hits'] or n!=x['count'] or d['denominator']!=n or sum(q['count'] for q in x['reliability'])!=n:raise ValueError('score denominator')
   if abs(x['log_loss_sum']-float(arr['loss_sum'][PARTS[fold-1],seed-42,i].sum()))>1e-8 or abs(x['brier_sum']-float(arr['brier_sum'][PARTS[fold-1],seed-42,i].sum()))>1e-8:raise ValueError('score sum reconciliation')
   if d['called']+d['abstentions']!=n or d['long_correct']+d['long_incorrect']+d['short_correct']+d['short_incorrect']!=d['called']:raise ValueError('classification counts')
  for x in cell['head_active_slices']:
   if x['policy'] not in POLICIES or x['expert'] not in range(1,7) or x['scope'] not in ('all_active_hits','screened_active_hits') or sum(q['count'] for q in x['score']['reliability'])!=x['score']['count']:raise ValueError('head active cohort')
 for fold in (1,2,3):
  values=[x['mixture_scopes']['all_three_screens'][0]['count'] for x in v['cells'] if x['fold']==fold]
  if len(values)!=3 or len(set(values))!=1:raise ValueError('intersection cohort denominator')
 out={'status':scope6a.status('pass_all_registered_scoring_diagnostics'),'design_sha256':design,'predictive_detail_commit_sha256':sha(folder/'COMMIT.json'),'scoring_commit_sha256':sha(sf/'COMMIT.json'),'cells':9,'mixture_cohorts':3,'head_active_slices_per_cell':60,'sum_tolerance':1e-8};store6a.put_once(ROOT/'receipts/SCORING_COMPLETENESS.json',store6a.encode(out));return out
