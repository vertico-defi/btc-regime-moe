"""Reconcile two strict pre-decision OKX trade windows to verified full bars."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np,pandas as pd,pyarrow as pa,pyarrow.compute as pc,pyarrow.parquet as pq
ROOT=Path('runs/okx_trade_timing');DATA=Path('../data/okx/spot');STEP=30_000_000_000;LATE=25_000_000_000
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def bins(ns,q,side,lo,n):
 ok=(ns>=lo)&(ns<lo+n*STEP);u=ns[ok]-lo;b=(u//STEP).astype('int64');late=(u%STEP)>=LATE;qq=q[ok];ss=side[ok];bad=(~np.isin(ss,['buy','sell']))|~np.isfinite(qq)|(qq<=0);signed=qq*np.where(ss=='buy',1.,-1.);return b,late,qq,signed,bad

def main():
 p=argparse.ArgumentParser();p.add_argument('--months',default='');p.add_argument('--resume',action='store_true');a=p.parse_args();ROOT.mkdir(parents=True,exist_ok=True)
 for date in pd.date_range('2025-06-01','2026-06-01',freq='MS'):
  month=date.strftime('%Y-%m')
  if a.months and month not in a.months.split(','):continue
  dest=ROOT/(month+'.parquet');meta=ROOT/(month+'.json');raw=DATA/'BTC-USDT-trades/monthly'/(month+'.parquet');check=DATA/'BTC-USDT-trades/checks'/(month+'.json');bars=DATA/'BTC-USDT'/(month+'.parquet');flow=Path('runs/trade_direction')/(month+'.parquet');sources={str(p):sha(p) for p in (raw,check,bars,flow)}
  if a.resume and dest.exists() and meta.exists():
   m=json.loads(meta.read_text());assert m['source_sha256']==sources and m['output_sha256']==sha(dest);print('reuse',month,flush=True);continue
  print('phase=extract_month',month,flush=True);df=pd.read_parquet(bars,columns=['bar_close_utc','trade_count','volume_btc','trade_archive_status']);f=pd.read_parquet(flow,columns=['t','okx_direction','okx_valid']);t=pd.to_datetime(df.bar_close_utc,utc=True).astype('datetime64[ns, UTC]').astype('int64').to_numpy();assert np.array_equal(t//1000,f.t.to_numpy('int64')) and np.all(np.diff(t)==STEP);lo=int(t[0]-STEP);n=len(t);ce=np.zeros(n,dtype='int64');cl=np.zeros(n,dtype='int64');ve=np.zeros(n);vl=np.zeros(n);se=np.zeros(n);sl=np.zeros(n);invalid=np.zeros(n,dtype='int64');day_counts={}
  for batch in pq.ParquetFile(raw).iter_batches(batch_size=500000,columns=['time_utc','side','size_btc']):
   table=pa.Table.from_batches([batch]);ns=pc.cast(table['time_utc'],pa.timestamp('ns',tz='UTC')).combine_chunks().to_numpy().astype('datetime64[ns]').astype('int64');side=table['side'].combine_chunks().to_numpy(zero_copy_only=False);q=pc.cast(table['size_btc'],pa.float64()).combine_chunks().to_numpy(zero_copy_only=False);u,c=np.unique(ns//(86400*1_000_000_000),return_counts=True)
   for day,count in zip(u,c):day_counts[day]=day_counts.get(day,0)+int(count)
   b,late,qq,ss,bad=bins(ns,q,side,lo,n);ce+=np.bincount(b[~late],minlength=n);cl+=np.bincount(b[late],minlength=n);ve+=np.bincount(b[~late],weights=qq[~late],minlength=n);vl+=np.bincount(b[late],weights=qq[late],minlength=n);se+=np.bincount(b[~late],weights=ss[~late],minlength=n);sl+=np.bincount(b[late],weights=ss[late],minlength=n);invalid+=np.bincount(b,weights=bad.astype('int64'),minlength=n).astype('int64')
  checks=json.loads(check.read_text());days=pd.to_datetime(t-STEP,unit='ns',utc=True).strftime('%Y-%m-%d');daygood={d:d in checks and not checks[d]['gaps'] and day_counts.get(int(pd.Timestamp(d,tz='UTC').value//(86400*1_000_000_000)),0)==checks[d]['rows'] for d in set(days)};quality=np.array([daygood[d] for d in days]);count_ok=(ce+cl)==df.trade_count.to_numpy();volume_ok=np.isclose(ve+vl,df.volume_btc.to_numpy(float),rtol=1e-8,atol=1e-10);direction=f.okx_direction.to_numpy(float);signed_ok=np.isclose(se+sl,direction*(ve+vl),rtol=1e-6,atol=1e-8);status=df.trade_archive_status.astype(str).str.startswith('verified').to_numpy();good=quality&status&f.okx_valid.to_numpy(bool)&count_ok&volume_ok&signed_ok&(invalid==0);full=np.where(good,se+sl,np.nan);timing=np.where(good,sl/5-se/25,np.nan);out=pd.DataFrame({'t':t//1000,'whole_signed_btc':full,'timing_btc_per_second':timing,'valid':good,'early_count':ce,'late_count':cl});tmp=dest.with_suffix('.tmp');out.to_parquet(tmp,index=False);tmp.replace(dest);stats={'month':month,'bars':n,'eligible':int(good.sum()),'missing_or_incomplete':int((~good).sum()),'count_mismatch':int((~count_ok).sum()),'volume_mismatch':int((~volume_ok).sum()),'signed_mismatch':int((~signed_ok&f.okx_valid.to_numpy(bool)).sum()),'failed_daily_audit_days':[d for d,x in daygood.items() if not x],'verified_zero_early':int((good&(ce==0)).sum()),'verified_zero_late':int((good&(cl==0)).sum()),'source_sha256':sources,'output_sha256':sha(dest)};meta.write_text(json.dumps(stats,indent=2)+'\n');print('phase=extract_complete',json.dumps(stats),flush=True)
 print('phase=feature_extraction_complete',flush=True)
if __name__=='__main__':main()
