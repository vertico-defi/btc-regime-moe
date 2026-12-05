"""Extract audited pre-decision 30-second taker-side imbalance from local trades."""
import argparse,calendar,hashlib,json,subprocess,tempfile
from pathlib import Path
import numpy as np,pandas as pd,pyarrow as pa,pyarrow.compute as pc,pyarrow.parquet as pq
BASE=Path('..');OUT=Path('runs/trade_direction');STEP=30_000_000_000
DT=np.dtype([(k,'<i8') for k in ('id','t','p','q','side')])
def main():
 p=argparse.ArgumentParser();p.add_argument('--months',default='');a=p.parse_args();OUT.mkdir(parents=True,exist_ok=True)
 files=sorted((BASE/'data/gate/spot/BTC-USDT/monthly').glob('20??-??.parquet'))
 for f in files:
  month=f.stem
  if not ('2024-10'<=month<='2026-06') or (a.months and month not in a.months.split(',')):continue
  dst=OUT/f'{month}.parquet'
  if dst.exists():print('reuse',month,flush=True);continue
  okpath=BASE/'data/okx/spot/BTC-USDT'/f.name;raw=BASE/'data/okx/spot/BTC-USDT-trades/monthly'/f.name;src=BASE/'data/gate/spot/BTC-USDT/source/spot/deals'/month.replace('-','')/f'BTC_USDT-{month.replace("-","")}.csv.gz'
  if not okpath.exists() or not raw.exists() or not src.exists():raise FileNotFoundError(month)
  gate=pq.read_table(f,columns=['bar_close','trade_quality','trade_count','volume_btc']).to_pandas();ok=pq.read_table(okpath,columns=['bar_close_utc','trade_archive_status','trade_count','volume_btc']).to_pandas();t=pd.to_datetime(gate.bar_close,utc=True).astype('int64').to_numpy();assert np.array_equal(t,pd.to_datetime(ok.bar_close_utc,utc=True).astype('int64').to_numpy());n=len(t);lo=int(t[0]-STEP);hi=int(t[-1]);gc=np.zeros(n,dtype='int64');gv=np.zeros(n);gs=np.zeros(n);gbad=np.zeros(n,dtype='int64')
  print('phase=gate_side',month,flush=True)
  with tempfile.TemporaryDirectory(dir=OUT) as td:
   tmp=Path(td)/'tape.bin';subprocess.run([str(BASE/'studies/gate_archive_opportunities/work/bin/tape'),str(src),str(tmp)],check=True);tape=np.memmap(tmp,dtype=DT,mode='r');ix=np.searchsorted(tape['t'],[lo,hi]);chunk=tape[ix[0]:ix[1]];b=((chunk['t']-lo)//STEP).astype('int64');q=chunk['q'].astype('float64')/1e12;side=chunk['side'];gc+=np.bincount(b,minlength=n);gv+=np.bincount(b,weights=q,minlength=n);gs+=np.bincount(b,weights=q*np.where(side==2,1,-1),minlength=n);gbad+=np.bincount(b,weights=(~np.isin(side,[1,2])).astype('int64'),minlength=n).astype('int64');del chunk,tape
  oc=np.zeros(n,dtype='int64');ov=np.zeros(n);os=np.zeros(n);obad=np.zeros(n,dtype='int64');print('phase=okx_side',month,flush=True)
  for batch in pq.ParquetFile(raw).iter_batches(batch_size=500000,columns=['time_utc','side','size_btc']):
   table=pa.Table.from_batches([batch]);ns=pc.cast(table['time_utc'],pa.timestamp('ns',tz='UTC')).combine_chunks().to_numpy().astype('datetime64[ns]').astype('int64');sel=(ns>=lo)&(ns<hi);b=((ns[sel]-lo)//STEP).astype('int64');q=pc.cast(table['size_btc'],pa.float64()).combine_chunks().to_numpy(zero_copy_only=False)[sel];side=table['side'].combine_chunks().to_numpy(zero_copy_only=False)[sel];oc+=np.bincount(b,minlength=n);ov+=np.bincount(b,weights=q,minlength=n);os+=np.bincount(b,weights=q*np.where(side=='buy',1,-1),minlength=n);obad+=np.bincount(b,weights=(~np.isin(side,['buy','sell'])|~np.isfinite(q)|(q<0)).astype('int64'),minlength=n).astype('int64')
  gqual=gate.trade_quality.isin(['observed','verified_zero']).to_numpy();oqual=ok.trade_archive_status.astype(str).str.startswith('verified').to_numpy();gmatch=(gc==gate.trade_count.to_numpy())&np.isclose(gv,gate.volume_btc.to_numpy(),rtol=1e-8,atol=1e-10)&(gbad==0)&gqual;omatch=(oc==ok.trade_count.to_numpy())&np.isclose(ov,ok.volume_btc.to_numpy(),rtol=1e-8,atol=1e-10)&(obad==0)&oqual;gi=np.divide(gs,gv,out=np.zeros(n),where=gv>0);oi=np.divide(os,ov,out=np.zeros(n),where=ov>0);gi[~gmatch]=np.nan;oi[~omatch]=np.nan
  pd.DataFrame({'t':t//1000,'gate_direction':gi.astype('float32'),'okx_direction':oi.astype('float32'),'gate_valid':gmatch,'okx_valid':omatch}).to_parquet(dst,index=False);stats={'month':month,'bars':n,'gate_valid':int(gmatch.sum()),'okx_valid':int(omatch.sum()),'gate_verified_zero':int((gmatch&(gc==0)).sum()),'okx_verified_zero':int((omatch&(oc==0)).sum()),'gate_side_conflicts':int((gbad>0).sum()),'okx_bad_side':int((obad>0).sum()),'gate_count_mismatch':int((gc!=gate.trade_count.to_numpy()).sum()),'okx_count_mismatch':int((oc!=ok.trade_count.to_numpy()).sum())};(OUT/f'{month}.json').write_text(json.dumps(stats,indent=2));print(json.dumps(stats),flush=True)
 print('phase=direction_extraction_complete',flush=True)
if __name__=='__main__':main()
