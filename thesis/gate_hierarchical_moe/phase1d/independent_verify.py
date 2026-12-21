"""Recompute primary and secondary comparisons from persisted daily sums."""
from pathlib import Path
import json,numpy as np,pandas as pd
P=Path(__file__).resolve().parent;R=P/'results';d=pd.read_csv(R/'daily.csv');b=pd.read_csv(R/'contrasts_bootstrap.csv');s=pd.read_csv(R/'scores.csv');co=pd.read_csv(R/'coefficients.csv');tie=pd.read_csv(R/'tie_counts.csv');sign=json.loads((R/'sign_reconciliation.json').read_text());names=['P2_minus_P0','P1_minus_P0','P2_minus_P1','P2_minus_Q','U_minus_P0'];days={};checks=[]
for fold in (1,2,3):
 f=d[d.fold==fold].sort_values('date');assert len(f)>14 and not f.date.duplicated().any();assert (np.diff(pd.to_datetime(f.date).values).astype('timedelta64[D]').astype(int)==1).all();assert f.hits.sum()==s[(s.fold==fold)&(s.model=='P0')].hits.iloc[0];days[fold]=f
 for model in ('neutral','P0','P1','P2','Q','U'):
  x=s[(s.fold==fold)&(s.model==model)].iloc[0];assert abs(f[model+'_loss_sum'].sum()/f.hits.sum()-x.log_loss)<1e-12
for width in (3,7,14):
 rng=np.random.default_rng(20261219);draw=[]
 for _ in range(5000):
  num=np.zeros(len(names));den=0
  for f in days.values():
   L=len(f);starts=rng.integers(0,L-width+1,size=(L+width-1)//width);idx=(starts[:,None]+np.arange(width)).ravel()[:L];den+=f.hits.to_numpy()[idx].sum();num+=np.array([f[k+'_sum'].to_numpy()[idx].sum() for k in names])
  draw.append(num/den if den else np.full(len(names),np.nan))
 draw=np.asarray(draw)
 for i,name in enumerate(names):
  num=sum(f[name+'_sum'].sum() for f in days.values());den=sum(f.hits.sum() for f in days.values());q=b[(b.block_days==width)&(b.contrast==name)].iloc[0];assert abs(num/den-q.pooled)<1e-12;valid=np.isfinite(draw[:,i]);assert int(valid.sum())==q.valid_draws and abs(np.quantile(draw[valid,i],.025)-q.lower_95)<1e-12 and abs(np.quantile(draw[valid,i],.975)-q.upper_95)<1e-12;checks.append({'contrast':name,'block_days':width,'pooled_from_daily':num/den,'interval_matches':True,'valid_draws':int(valid.sum())})
cl=pd.read_csv(R/'cluster_sensitivity.csv');row={'clusters':int(cl.clusters.sum())}
for name in names:row[name]=float(np.average(cl[name+'_cluster_weighted'],weights=cl.clusters))
pd.DataFrame([row]).to_csv(R/'cluster_pooled.csv',index=False);pd.DataFrame(checks).to_csv(R/'daily_reconciliation.csv',index=False)
expected={'all_observed_V_hits':24880,'D_hits':18461,'D_correct_T':11502,'A_same_hits':6397,'A_same_correct_T':2665,'zero_product_hits':22,'zero_lower':13,'nonzero_correct_plus_Z':15234,'D_low_hits':2830,'D_low_correct_T':2139,'D_high_hits':15631,'D_high_correct_T':9363};comparison={k:{'expected':v,'actual':sign[k],'match':v==sign[k]} for k,v in expected.items()};(R/'reference_reconciliation.json').write_text(json.dumps(comparison,indent=2));assert all(x['match'] for x in comparison.values());assert (tie[tie.model=='Q'].ties_at_zero_product==0).all() and (tie[tie.model=='Q'].zero_product_non_ties>0).all();assert np.allclose(co[co.model=='U_trend_plus_reversion'].g,0,atol=1e-12)
(P/'verification.json').write_text(json.dumps({'status':'pass','daily_loss_arithmetic':'pass','all_15_bootstrap_reproductions':'pass','zero_hit_days':int((d.hits==0).sum()),'phase1c_gains':'pass','inferred_sign_counts':'all_match','Q_tie_discrepancy':'zero-product V hits have T=0 but Z!=0, so Q predicts non-neutral; not a data discrepancy','cluster_count':row['clusters'],'U_minus_P0_note':'differences around 1e-16 are floating-point noise'},indent=2));print('INDEPENDENT_VERIFICATION_PASS',len(checks),'zero_hit_days',int((d.hits==0).sum()),'pooled_clusters',row['clusters'],flush=True)
