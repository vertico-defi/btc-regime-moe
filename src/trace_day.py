"""Trace example Gate labels to trade tape and reconstructed book rows."""
import argparse, csv, gzip, json
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd

def main():
 p=argparse.ArgumentParser(); p.add_argument('--root',default='..'); p.add_argument('--output',default='runs/full/july1_trace.json'); a=p.parse_args(); root=Path(a.root); base=root/'data/gate/spot/BTC-USDT'; day='2026-07-01'; times=[pd.Timestamp(day+' '+x,tz='UTC') for x in ('00:01:00','00:05:00','00:10:00')]
 tape=base/'source/spot/deals/202607/BTC_USDT-202607.csv.gz'; choices=[None]*len(times)
 with gzip.open(tape,'rt') as f:
  for row in csv.reader(f):
   ts=float(row[0]);
   if ts>times[-1].timestamp()+300: break
   for i,t in enumerate(times):
    if ts>t.timestamp() and (choices[i] is None or ts<choices[i][0]): choices[i]=(ts,row)
 if any(x is None for x in choices): raise ValueError('No next execution in scanned range')
 book=pd.read_parquet(base/'monthly/2026-07.parquet',columns=['bar_close','book_timestamp','book_available_at','book_quality','bid_price','ask_price'])
 out=[]
 for t,choice in zip(times,choices):
  prev=book.loc[book.bar_close==t].iloc[0]; future=book.loc[book.bar_close==t+pd.Timedelta(seconds=60)].iloc[0]
  assert prev.book_timestamp<t and prev.book_available_at<t
  assert future.book_timestamp<t+pd.Timedelta(seconds=60) and future.book_available_at<t+pd.Timedelta(seconds=60)
  ts,row=choice
  out.append({'decision_utc':t.isoformat(),'input_book_timestamp_utc':prev.book_timestamp.isoformat(),'input_book_available_utc':prev.book_available_at.isoformat(),'input_book_quality':prev.book_quality,'input_bid':float(prev.bid_price[0]),'input_ask':float(prev.ask_price[0]),'next_trade_utc':datetime.fromtimestamp(ts,timezone.utc).isoformat(),'next_trade_id':row[1],'next_trade_price':float(row[2]),'next_trade_quantity':float(row[3]),'target_midpoint_utc':(t+pd.Timedelta(seconds=60)).isoformat(),'target_book_timestamp_utc':future.book_timestamp.isoformat(),'target_book_available_utc':future.book_available_at.isoformat(),'target_book_quality':future.book_quality,'target_bid':float(future.bid_price[0]),'target_ask':float(future.ask_price[0]),'target_midpoint':float((future.bid_price[0]+future.ask_price[0])/2)})
 result={'note':'Trade rows are raw source; books are reconstructed research rows, not independent raw-book replay. These are label traces, not model predictions. First 10 minutes only; tape scan assumes the source is timestamp ordered.','trade_archive':tape.name,'book_partition':'2026-07.parquet','records':out}; Path(a.output).write_text(json.dumps(result,indent=2)); print(json.dumps(result,indent=2))
if __name__=='__main__': main()
