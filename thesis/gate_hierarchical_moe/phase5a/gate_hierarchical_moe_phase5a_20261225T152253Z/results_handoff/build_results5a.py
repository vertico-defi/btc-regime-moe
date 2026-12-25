"""Produce a private-safe narrative from verified aggregate reporting tables."""
import collections,hashlib,json,re,statistics
from datetime import datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];HERE=Path(__file__).resolve().parent

def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(n):return json.loads((ROOT/n).read_text())
def main():
 report=read('REPORT_VERIFIED.json');science=read('SCIENCE_COMPLETE.json')
 if report['status']!='pass' or science['status']!='pass':raise ValueError('verified science required')
 for n in ('tables/intervals.json','tables/linked_metrics.json','tables/annual_metrics.json','tables/trade_matching.json','tables/expert_banks.json','tables/states.json','tables/descriptive.json'):
  if digest(ROOT/'review'/n)!=report['files'][n]:raise ValueError('report table changed '+n)
 ar=read('synthesis_v2/review/ARCHIVE_VERIFIED.json');zipfile=ROOT/'synthesis_v2/review/phase5a_regime_gate_review_small.zip'
 if ar['status']!='pass_thesis_synthesis_archive' or digest(zipfile)!=ar['sha256']:raise ValueError('archive identity')
 synth=read('synthesis_v2/VERIFIED.json')
 for n,h in synth['files'].items():
  if digest(ROOT/'synthesis_v2'/n)!=h:raise ValueError('thesis artifact changed '+n)
 f=read('forecast_addendum/unique_forecasts.json');fr=read('forecast_addendum/VERIFIED.json')
 if digest(ROOT/'forecast_addendum/unique_forecasts.json')!=fr['output_sha256']:raise ValueError('routing source changed')
 lines=['# Phase 5A results handoff','','**Scientific results are available; the protocol-required inspection entry point remains unresolved.** The figures below are retrospective, gross of transaction costs and funding, and conditional on fixed fitted models. Shared dates recur across seed pairs.','','## Linked trading outcomes','','Means across nine linked crossed-seed pairs; gross return and maximum drawdown are fractions. Turnover is summed across the three linked years.','','| Configuration | Gross return | Sharpe | Maximum drawdown | Turnover |','|---|---:|---:|---:|---:|']
 linked=read('review/tables/linked_metrics.json')
 for c,a in [('X1','A'),('X1','N'),('X1H','A'),('X1H','N')]:
  q=[v for v in linked if v['condition']==c and v['arm']==a and v['group']=='all'];assert len(q)==1;x=q[0];lines.append(f"| {c} {a} | {x['gross_return']:.4f} | {x['sharpe']:.4f} | {x['max_drawdown']:.4f} | {x['turnover']:.1f} |")
 lines+=['','## Paired seven-day bootstrap comparisons','','Intervals use the same historical dates across models and 5,000 draws. All are pointwise intervals; only DH_all is the registered primary.','','| Contrast | Estimate | 95% interval |','|---|---:|---:|']
 rows=[v for v in read('review/tables/intervals.json') if v['block_days']==7];assert len(rows)==10
 for x in rows:
  if x['valid']!=5000 or x['undefined']!=0:raise ValueError('unexpected bootstrap support')
  lines.append(f"| {x['contrast']} | {x['estimate']:+.4f} | [{x['lower']:+.4f}, {x['upper']:+.4f}] |")
 lines+=['','DH is nonlinear minus affine with HMM context; D0 is the corresponding price-only gap. GN and GA compare each gate with and without HMM context; I = DH − D0. The primary interval includes zero, and the interaction interval also includes zero. A positive interaction can result from a weaker affine gate.','','## Annual sensitivity','','Each row is the mean of nine annual seed-pair accounts. Annual Sharpes are descriptive and are not averaged to obtain the linked Sharpe above.','','| Year | Configuration | Gross return | Sharpe | Maximum drawdown | Turnover |','|---:|---|---:|---:|---:|---:|']
 annual=read('review/tables/annual_metrics.json');assert len(annual)==12
 for x in sorted(annual,key=lambda x:(x['year'],x['condition'],x['arm'])):lines.append(f"| {x['year']} | {x['condition']} {x['arm']} | {x['gross_return']:.4f} | {x['sharpe']:.4f} | {x['max_drawdown']:.4f} | {x['turnover']:.1f} |")
 loo=read('review/tables/descriptive.json')['leave_one_seed_out']['DH'];u=loo['upstream'];g=loo['gate'];t=f['unique_package_totals'];banks=read('review/tables/expert_banks.json');pairs=[p for b in banks for p in b['pairs']];assert len(pairs)==54
 vals=lambda k:[p[k] for p in pairs if p[k] is not None]
 corr=vals('forecast_correlation');dis=vals('direction_disagreement');states=read('review/tables/states.json');occ=[s['occupancy_share'] for a in states for b in a['blocks'] if b['block']=='E' for s in b['states']];assert len(occ)==18
 lines+=['',f"Leaving out one upstream seed changes DH_all from {min(u.values()):+.4f} to {max(u.values()):+.4f}; leaving out one gate seed gives {min(g.values()):+.4f} to {max(g.values()):+.4f}. Fold-specific E-state occupancy ranges from {min(occ):.3f} to {max(occ):.3f}; state identifiers are not aligned across folds.",'',f"Across 54 unique-bank expert pairs, forecast correlations range from {min(corr):.3f} to {max(corr):.3f}; directional disagreement ranges from {min(dis):.3f} to {max(dis):.3f}. These pairs share dates and are not independent replications.",'',f"Across nine unique fold/upstream packages, {t['p20']:,} of {t['eligible']:,} eligible origins pass p20. At {t['reachable']:,} of those, the expert convex hull permits at least two assumed-flat actions; {t['both_sides']:,} permit both directions. This bounds instantaneous action reachability, not profit or subsequent path differences.",'','For states supported in both validation and evaluation, the validation-selected expert remained the evaluation winner in 6 of 45 repeated gate-seed rows (2 of 15 unique bank/state cells). Its mean evaluation log loss exceeded the equal mixture by 0.000637. This is descriptive and does not establish a causal regime effect.','','## Trade matching','','Mean annual comparison counts across 27 fold/seed cells. Unique fills are reported jointly across both sides of each comparison; occupied counts indicate a unique fill when the other account was occupied. These are aggregate counts, not individual trade records.','','| Comparison | Common same-side fills | Unique fills, both sides | Unique fills while other occupied | Opposite-side simultaneous fills |','|---|---:|---:|---:|---:|']
 groups=collections.defaultdict(list)
 for x in read('review/tables/trade_matching.json'):groups[x['comparison']].append(x)
 for name,v in sorted(groups.items()):
  assert len(v)==27
  avg=lambda fn:statistics.mean(fn(x) for x in v)
  lines.append(f"| {name} | {avg(lambda x:x['common_same']):.1f} | {avg(lambda x:x['left_only']+x['right_only']):.1f} | {avg(lambda x:x['left_only_other_state']['other_occupied']+x['right_only_other_state']['other_occupied']):.1f} | {avg(lambda x:x['simultaneous_opposite']):.2f} |")
 logs=[json.loads(line) for line in (ROOT/'logs/stages.jsonl').read_text().splitlines()];span=(datetime.fromisoformat(logs[-1]['utc'])-datetime.fromisoformat(logs[0]['utc'])).total_seconds();assert span>0
 lines+=['','## Evidence and limits','',f"The logged stage sequence spans {span/3600:.2f} hours from its first entry to the final verified stage; this is not a measurement of total project wall time. The recorded inventory comprises 3 selected HMM fits from 9 starts, 54 inherited controls, 54 new gates, 108 annual accounts, 36 linked accounts, 39,456 daily returns, 10 contrasts and 30 intervals.",'','The compact review archive omits private prices, labels, fitted checkpoints and individual ledgers; its offline verifier cannot independently recreate those excluded inputs. The HMM representation, memory and added gate capacity change together, so the results do not isolate a causal regime effect. A future study should evaluate genuinely complementary experts against matched controls on a previously untouched evaluation period.','','The original scientific and report receipts remain intact. Automatic approval review rejected replacing the frozen launcher; the required original inspection entry point is not yet available.']
 out='\n'.join(lines)+'\n';p=HERE/'RESULTS.md'
 if p.exists():raise ValueError('preserve existing handoff')
 p.write_text(out);print(json.dumps({'status':'pass_aggregate_handoff','sha256':digest(p),'groups':len(groups),'annual_rows':len(annual),'intervals':len(rows),'source_design_sha256':science['design_sha256'],'original_entrypoint_available':False},sort_keys=True))
if __name__=='__main__':main()
