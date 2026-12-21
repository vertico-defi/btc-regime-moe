"""Consolidate independently saved account replays; never refits models."""
from pathlib import Path
import json,datetime
import pandas as pd
P=Path(__file__).resolve().parent

def main():
 metrics=[];daily=[]
 for p in sorted((P/'runs/phase1').glob('fold*_seed*/*_arm*.json')):
  x=json.loads(p.read_text());common={k:x[k] for k in ('fold','seed','arm')};common['replay']=x['mode'];metric=dict(common)
  for k in ('complete','reason','gross_compounded','sharpe','maximum_drawdown','turnover','elapsed_seconds'):metric[k]=x.get(k)
  for k,v in x.get('predictive',{}).items():metric['predictive_'+k]=v
  metric['closed_trades']=len(x.get('trades',[]));metrics.append(metric)
  equity={int(k):v for k,v in x.get('utc_boundary_equity',{}).items()};valid={int(k):v for k,v in x.get('utc_boundary_valid',{}).items()}
  for day in sorted(equity):
   if day+1 not in equity:continue
   date=(datetime.date(1970,1,1)+datetime.timedelta(days=day)).isoformat();r=equity[day+1]/equity[day]-1 if valid.get(day) and valid.get(day+1) and equity[day]>0 else None
   daily.append(dict(common,date=date,daily_return=r))
 out=P/'results';out.mkdir(exist_ok=True);pd.DataFrame(metrics).to_csv(out/'metrics.csv',index=False);pd.DataFrame(daily).to_csv(out/'daily_returns.csv',index=False);print('CONSOLIDATED',len(metrics),len(daily),flush=True)
if __name__=='__main__':main()
