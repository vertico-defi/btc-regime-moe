"""Observed 30-second grid proxy for the documented 15m/-25bp sensitivity."""
import argparse,json
from argparse import Namespace
from pathlib import Path
import numpy as np,pandas as pd
from study import load,STEP

def label_grid(t,ask,bid,aq,bq,book_us,valid,size=.001,fee=.0005,steps=30):
 t=np.asarray(t,dtype='int64');n=len(t);ask=np.asarray(ask,float);bid=np.asarray(bid,float);aq=np.asarray(aq,float);bq=np.asarray(bq,float);book=np.asarray(book_us,float);valid=np.asarray(valid,bool);idx=np.arange(n);reason=np.full(n,'entry_missing',dtype='<U32');label=np.full(n,-1,dtype='int8');event=np.zeros(n,dtype='int16');worst=np.full(n,np.inf);j=np.minimum(idx+1,n-1);entry_ok=(t[j]==t+STEP)&valid[j]&np.isfinite(ask[j])&(ask[j]>0)&(aq[j]>=size)&np.isfinite(book[j])&(book[j]>=t+500_000)&(book[j]<t[j]);entry=ask[j];active=entry_ok.copy();reason[active]='active'
 for k in range(1,steps+2):
  j=np.minimum(idx+k,n-1);grid=(t[j]==t+k*STEP);good=grid&valid[j]&np.isfinite(bid[j])&(bid[j]>0)&(bq[j]>=size)&np.isfinite(book[j])&(book[j]<t[j]);bad=active&~good;reason[bad]='path_missing_or_depth';active[bad]=False
  net=(bid[j]*(1-fee)-entry*(1+fee))/entry;worst=np.minimum(worst,np.where(active&good,net,np.inf));tp=active&(net>=.002);sl=active&(net<=-.0025)
  if k==steps+1:
   # Barrier and timeout share the grid timestamp: do not infer an ordering.
   tie=tp|sl;reason[tie]='barrier_timeout_tie';active[tie]=False;timeout=active;label[timeout]=2;event[timeout]=k;reason[timeout]='timeout';active[timeout]=False
  else:
   label[tp]=0;label[sl]=1;event[tp|sl]=k;reason[tp]='profit_target';reason[sl]='loss_limit';active[tp|sl]=False
 return label,event,reason,np.where(np.isfinite(worst),np.minimum(worst,0),np.nan)

def main():
 p=argparse.ArgumentParser();p.add_argument('--out',default='runs/opportunity_v2');a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True);d,paths=load(Namespace(root='..',labels='runs/full/trades_v2',start='2024-10',end='2026-06'),Path('runs/study'));depth=pd.concat([pd.read_parquet(Path('runs/historical_depth')/p[0].name) for p in paths],ignore_index=True);d=d.merge(depth,on='t',how='left',validate='one_to_one',sort=False);t=d.t.to_numpy('int64');lab,event,reason,worst=label_grid(t,d.gate_ask,d.gate_bid,d.gate_ask_qty,d.gate_bid_qty,d.gbook_us,d.gvalid.fillna(False));pd.DataFrame({'t':t,'label':lab,'event_step':event,'reason':reason,'worst_net':worst}).to_parquet(out/'grid_labels.parquet',index=False);counts=pd.DataFrame({'month':pd.to_datetime(t,unit='us',utc=True).strftime('%Y-%m'),'reason':reason}).value_counts().rename('count').reset_index();counts.to_csv(out/'label_counts.csv',index=False);print(json.dumps({'phase':'grid_labels_complete','counts':pd.Series(reason).value_counts().to_dict(),'warning':'sampled-grid trigger proxy, not 500ms fills or continuous first passage'},indent=2),flush=True)
if __name__=='__main__':main()
