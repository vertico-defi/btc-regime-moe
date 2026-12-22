"""Synthetic full-sized aggregate fixture for report/archive integration only.
This does not exercise production evaluation, training, data or replays.
"""
from pathlib import Path
import json,hashlib
import numpy as np,pandas as pd
import paired,engine
from phase3a_report import ARMS

def prepare(outdir):
 root=Path(outdir).resolve(); real=Path(__file__).resolve().parent.parent
 if root==real or real in root.parents or root in real.parents:raise ValueError('fixture root must be separate')
 root.mkdir(parents=True,exist_ok=True);out=root/'review';out.mkdir(exist_ok=True)
 rng=np.random.default_rng(319);days=pd.date_range('2023-01-01','2025-12-31');annual=[];daily=[];entries=[]
 for arm in ARMS:
  for seed in (42,43,44):
   for fold in (1,2,3):
    ds=days[days.year==2022+fold];r=rng.normal(.0001,.008,len(ds));wealth=np.r_[1.,np.cumprod(1+r)];dd=float(np.max(1-wealth/np.maximum.accumulate(wealth)))
    for t,v in zip(ds,r):daily.append({'fold':fold,'seed':seed,'arm':arm,'cell':'phase3a','day':int(t.to_datetime64().astype('datetime64[D]').astype('int64')),'return':v,'quote_start_valid':True,'quote_end_valid':True})
    annual.append({'fold':fold,'seed':seed,'arm':arm,'cell':'phase3a','gross_return':wealth[-1]-1,'sharpe':np.sqrt(365)*np.mean(r)/np.std(r,ddof=1),'max_drawdown_fine':dd,'max_drawdown_daily':dd,'turnover':2,'trades':1,'min_equity':wealth.min(),'max_equity':wealth.max(),'end_equity':wealth[-1]})
    entries.append({'fold':fold,'seed':seed,'arm':arm,'group':-1,'fills':1,'hit_count':1,'timeout_count':0,'gap_count':0,'hit_log_growth':np.log(wealth[-1]),'timeout_log_growth':0.,'gap_log_growth':0.})
 daily=pd.DataFrame(daily);annual=pd.DataFrame(annual);linked=engine.linked(annual,daily)
 annual.to_csv(out/'annual_metrics.csv',index=False,float_format='%.17g');linked.to_csv(out/'linked_metrics.csv',index=False,float_format='%.17g');daily.to_csv(out/'daily_returns.csv.gz',index=False,float_format='%.17g')
 v=daily.sort_values(['arm','seed','day']).copy();v['mean_equity']=(1+v['return']).groupby([v['arm'],v['seed']]).cumprod();v.groupby(['day','arm'],as_index=False)['mean_equity'].mean().to_csv(out/'mean_daily_equity.csv',index=False,float_format='%.17g')
 annual.drop(columns=['seed']).groupby(['fold','arm'],as_index=False).mean(numeric_only=True).to_csv(out/'annual_means.csv',index=False)
 linked.drop(columns=['seed']).groupby(['arm'],as_index=False).mean(numeric_only=True).to_csv(out/'linked_means.csv',index=False)
 pd.DataFrame(entries).to_csv(out/'entry_groups.csv',index=False,float_format='%.17g')
 paired.compute(daily,out)
 pd.DataFrame([{'fold':f,'seed':s,'mean_abs_difference':.1} for f in (1,2,3) for s in (42,43,44)]).to_csv(out/'diversity.csv',index=False)
 pd.DataFrame([{'fold':f,'seed':s,'arm':a,'mean_effective_experts':3.5} for f in (1,2,3) for s in (42,43,44) for a in ('K','A','N')]).to_csv(out/'routing.csv',index=False)
 for name in ('influence','context','forecast_scores','trade_matching','reliability','historical_controls','U_reproduction'):
  pd.DataFrame([{'fixture_only':1}]).to_csv(out/(name+'.csv'),index=False)
 matches=[]
 for fold in (1,2,3):
  for seed in (42,43,44):
   l=annual[(annual.fold==fold)&(annual.seed==seed)&(annual.arm=='N')].iloc[0]
   for arm in ('A','F','S','U'):
    r=annual[(annual.fold==fold)&(annual.seed==seed)&(annual.arm==arm)].iloc[0];ll=np.log1p(l.gross_return);rr=np.log1p(r.gross_return)
    matches.append({'fold':fold,'seed':seed,'contrast':'N-'+arm,'common':0,'left_only':1,'right_only':1,'left_only_log':ll,'right_only_log':rr,'log_difference':ll-rr})
 pd.DataFrame(matches).to_csv(out/'match_summary.csv',index=False,float_format='%.17g')
 (out/'EVALUATION_COMMIT.json').write_text(json.dumps({'fixture_only':True,'status':'pass','annual_accounts':90,'linked_accounts':30,'daily_rows':32880,'paired_rows':33,'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir() if p.is_file()}}))
 return {'fixture_only':True,'status':'pass','scope':'synthetic report/archive data; does not execute production evaluator'}
