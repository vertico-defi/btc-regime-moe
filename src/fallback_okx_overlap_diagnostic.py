import pandas as pd,numpy as np,zipfile,pyarrow.parquet as pq,pyarrow as pa,pyarrow.compute as pc
s=pd.Timestamp('2026-11-24T16:00Z').value;e=pd.Timestamp('2026-11-25T00:00Z').value; a=[]
for b in pq.ParquetFile('../data/okx/spot/BTC-USDT-trades/monthly/2026-11.parquet').iter_batches(batch_size=500000,columns=['time_utc','trade_id','side','size_btc','price_usdt']):
 t=pa.Table.from_batches([b]).to_pandas(); t['ns']=pd.to_datetime(t.time_utc,utc=True).astype('datetime64[ns, UTC]').astype('int64');t=t[(t.ns>=s)&(t.ns<e)];a.append(t)
l=pd.concat(a).sort_values('trade_id').reset_index(drop=True)
with zipfile.ZipFile('runs/fallback_confirmation/raw/okx_trades/2026-11-25.zip') as z:
 r=pd.read_csv(z.open(z.namelist()[0]),float_precision='round_trip');r['ns']=r.created_time.astype('int64')*1000000;r=r[(r.ns>=s)&(r.ns<e)].sort_values('trade_id').reset_index(drop=True)
print('counts',len(l),len(r));print('columns',r.columns.tolist())
for x,y in [('trade_id','trade_id'),('ns','ns'),('side','side'),('size_btc','size'),('price_usdt','price')]:
 aa=l[x].to_numpy();bb=r[y].to_numpy();eq=aa==bb;bad=np.flatnonzero(~eq);print(x,'mismatch',len(bad));
 if len(bad):
  for i in bad[:3]:print(' ',i,'id',l.trade_id.iloc[i],repr(aa[i]),repr(bb[i]))
for x,y,tol in [('size_btc','size',1e-18),('price_usdt','price',1e-10)]:
 a=l[x].astype(float).to_numpy();b=r[y].to_numpy();bad=np.flatnonzero(~np.isclose(a,b,rtol=1e-14,atol=tol));print('floatcheck',x,'bad',len(bad),'max',np.max(np.abs(a-b)))
 for i in bad[:4]:print(' ',i,'id',l.trade_id.iloc[i],repr(a[i]),repr(b[i]))
