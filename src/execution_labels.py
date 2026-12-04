"""Stream Gate raw trades and find the next strictly later trade per grid time.

Month-end labels requiring next month's tape are left unresolved, never invented.
Trades are sorted within each chunk and candidates compared across all chunks.
"""
import argparse, json
from pathlib import Path
import numpy as np
import pandas as pd

def run(path,out):
 month=path.stem.split('-')[-1].split('.')[0]; start=pd.Timestamp(month[:4]+'-'+month[4:]+'-01',tz='UTC'); stop=start+pd.offsets.MonthBegin()
 grid=np.arange(start.value//1000,stop.value//1000,30_000_000,dtype='int64'); found=np.zeros(len(grid),bool); timestamp=np.zeros(len(grid),dtype='int64'); price=np.full(len(grid),np.nan); tradeid=np.full(len(grid),-1,dtype='int64'); qty=np.full(len(grid),np.nan)
 n=0; last=None; inversions=0
 for c in pd.read_csv(path,header=None,names=['timestamp','id','price','quantity','side'],dtype={'timestamp':'string','id':'int64','price':'float64','quantity':'float64'},chunksize=250000,compression='gzip'):
  # Decimal microseconds are retained without float rounding.
  ts=c.timestamp.str.split('.',n=1,expand=True); micro=ts[0].astype('int64').to_numpy()*1_000_000+ts[1].fillna('').str.pad(6,side='right',fillchar='0').str[:6].replace('', '0').astype('int64').to_numpy()
  inversions+=int((np.diff(micro)<0).sum())+int(last is not None and len(micro)>0 and micro[0]<last)
  if len(micro): last=micro[-1]
  order=np.argsort(micro,kind='stable'); micro=micro[order]
  pending=np.flatnonzero(grid<micro[-1]); j=np.searchsorted(micro,grid[pending],side='right'); good=j<len(micro); pending=pending[good]; j=j[good]
  better=(~found[pending]) | (micro[j]<timestamp[pending]); pending=pending[better]; j=j[better]; src=order[j]
  found[pending]=True; timestamp[pending]=micro[j]; price[pending]=c.price.to_numpy()[src]; tradeid[pending]=c.id.to_numpy()[src]; qty[pending]=c.quantity.to_numpy()[src]; n+=len(c)
 result=pd.DataFrame({'decision_us':grid,'next_trade_us':pd.array(np.where(found,timestamp,0),dtype='Int64'),'next_trade_id':pd.array(np.where(found,tradeid,0),dtype='Int64'),'next_trade_price':price,'next_trade_qty':qty}); result.loc[~found,['next_trade_us','next_trade_id']]=pd.NA
 tmp=out.with_suffix('.tmp'); result.to_parquet(tmp,index=False); tmp.replace(out)
 return {'month':month,'trades':n,'origins':len(grid),'matched_in_month':int(found.sum()),'unresolved_month_end':int((~found).sum()),'timestamp_inversions':inversions}

def main():
 p=argparse.ArgumentParser(); p.add_argument('--root',default='..'); p.add_argument('--output',default='runs/full/labels'); a=p.parse_args(); base=Path(a.root)/'data/gate/spot/BTC-USDT/source/spot/deals'; out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
 files=sorted(f for f in base.glob('20????/BTC_USDT-20????.csv.gz') if '202410'<=f.parent.name<='202608')
 print(json.dumps({'phase':'execution_label_validation','months':len(files)}),flush=True)
 for f in files:
  month=f.parent.name; dest=out/(month+'.parquet'); report=out/(month+'.json')
  if dest.exists() and report.exists() and 'timestamp_inversions' in json.loads(report.read_text()): print('reuse '+month,flush=True); continue
  print('labels '+month,flush=True); stats=run(f,dest); report.write_text(json.dumps(stats,indent=2)); print(json.dumps(stats),flush=True)
 print('execution label pass finished; full-history training has NOT started',flush=True)
if __name__=='__main__':main()
