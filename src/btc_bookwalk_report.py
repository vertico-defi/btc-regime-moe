"""Verify matched origin forecasts and publish paired quarterly and seven-day results."""
import json
from pathlib import Path
import numpy as np,pandas as pd
from historical_report import interval
from btc_bookwalk_train import FOLDS
ROOT=Path('runs/btc_bookwalk');rows=[];daily=[]
missing=[]
for fold,_ in FOLDS:
 if not all((ROOT/f'{fold}_{seed}_{name}_forecasts.parquet').exists() for seed in (11,23,37) for name in ('base','bookwalk')):
  missing.append(fold);continue
 for seed in (11,23,37):
  a=pd.read_parquet(ROOT/f'{fold}_{seed}_base_forecasts.parquet');b=pd.read_parquet(ROOT/f'{fold}_{seed}_bookwalk_forecasts.parquet');assert np.array_equal(a.t,b.t) and np.array_equal(a.actual_change,b.actual_change);y=a.actual_change.to_numpy();pa=a.prediction_change.to_numpy();pb=b.prediction_change.to_numpy();z=pd.DataFrame({'date':pd.to_datetime(a.t,unit='us',utc=True).dt.strftime('%Y-%m-%d'),'base':abs(y-pa),'bookwalk':abs(y-pb),'persistence':abs(y)});z['delta']=z.bookwalk-z.base;g=z.groupby('date').agg(n=('delta','size'),base=('base','sum'),bookwalk=('bookwalk','sum'),persistence=('persistence','sum'),delta=('delta','sum')).reset_index();g['fold']=fold;g['seed']=seed;daily.append(g)
d=pd.concat(daily,ignore_index=True);d.to_csv(ROOT/'daily.csv',index=False)
for fold,g in list(d.groupby('fold'))+([] if missing else [('pooled',d)]):
 n=int(g.n.sum());rows.append({'fold':fold,'seed_origins':n,'persistence_mae':float(g.persistence.sum()/n),'base_mae':float(g.base.sum()/n),'bookwalk_mae':float(g.bookwalk.sum()/n),'bookwalk_minus_base':float(g.delta.sum()/n),'paired_7day_ci':interval(g,'delta')})
Path('reports/btc-bookwalk-results.json').write_text(json.dumps({'complete_four_fold_comparison':not missing,'missing_folds':missing,'rows':rows},indent=2)+'\n');print(json.dumps({'phase':'analysis_complete','rows':rows,'missing_folds':missing}),flush=True)
