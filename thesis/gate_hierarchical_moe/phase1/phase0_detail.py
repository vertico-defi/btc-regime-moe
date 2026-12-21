"""Training-only label-support, delay, and overlap-cluster descriptions."""
from pathlib import Path
import json
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent

def ms(x):return int(pd.Timestamp(x).timestamp()*1000)
def main():
 x=pd.read_csv(P/'data/phase0_corrected.csv');t=x.decision_utc_ms.to_numpy('int64');spec=json.loads((P/'split_manifest.json').read_text());rows=[]
 for fold in spec['folds']:
  for block in ('A','B','C'):
   a,b=map(ms,fold[block]);use=(t>=a)&(t+600200<b)&x.eligible_at_t.to_numpy(bool);d=x.loc[use].copy();d['month']=pd.to_datetime(d.decision_utc_ms,unit='ms',utc=True).dt.strftime('%Y-%m')
   for month,g in d.groupby('month',sort=True):
    n=len(g);hits=g[g.outcome.isin([1,2])];dur=(hits.hit_utc_ms-hits.decision_utc_ms-100)/1000.;clusters=0
    for direction in (1,2):
     end=-1
     for r in hits[hits.outcome==direction].itertuples():
      if r.decision_utc_ms>end:clusters+=1
      end=max(end,int(r.hit_utc_ms))
    up=int((g.outcome==1).sum());down=int((g.outcome==2).sum());rows.append({'fold':fold['fold'],'block':block,'month':month,'eligible':n,'anchor_missing':int((g.anchor_observed==0).sum()),'censored':int((g.label_observed==0).sum()),'up':up,'down':down,'neither':int((g.outcome==0).sum()),'hit_rate_observed':(up+down)/int(g.label_observed.sum()) if g.label_observed.sum() else None,'up_fraction_of_hits':up/(up+down) if up+down else None,'hit_seconds_p10':float(dur.quantile(.1)) if len(dur) else None,'hit_seconds_p50':float(dur.quantile(.5)) if len(dur) else None,'hit_seconds_p90':float(dur.quantile(.9)) if len(dur) else None,'descriptive_overlap_clusters':clusters})
 out=P/'data/phase0_training_monthly_detail.csv';pd.DataFrame(rows).to_csv(out,index=False);print('DETAIL_COMPLETE',len(rows),flush=True)
if __name__=='__main__':main()
