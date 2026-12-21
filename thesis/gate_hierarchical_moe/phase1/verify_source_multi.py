"""Independent bounded row-group spot reconciliation across five years."""
from pathlib import Path
import numpy as np,pyarrow as pa,pyarrow.compute as pc,pyarrow.parquet as pq
P=Path(__file__).resolve().parent;ROOT=P.parents[1];mmap=np.memmap(ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64')
for m in ('2021-07','2022-01','2023-01','2024-01','2025-01','2025-12'):
 pf=pq.ParquetFile(ROOT/'orderbooks_100ms_top50'/f'BTCUSDT_spot_orderbook_100ms_top50_{m}.parquet');groups=[]
 for i in range(pf.num_row_groups):
  st=pf.metadata.row_group(i).column(0).statistics
  if st and st.has_min_max and st.min<='gate'<=st.max:groups.append(i)
 if not groups:raise ValueError('no gate groups '+m)
 checked=0
 for i in sorted(set((groups[0],groups[-1]))):
  b=pf.read_row_group(i,columns=['exchange','grid_ts_utc','last_book_ts_utc','book_status','bids','asks']).combine_chunks();clock=b['grid_ts_utc'].cast(pa.int64()).to_numpy();src=pc.fill_null(b['last_book_ts_utc'].cast(pa.int64()),-1).to_numpy();ex=np.asarray(b['exchange'].to_pylist());state=np.asarray(b['book_status'].to_pylist());ok=(ex=='gate')&(clock%100==0)&np.isin(state,['valid_50','slice_20','partial_depth','uncertain_depth'])&(src>=0)&(src<=clock*1000000)&((clock*1000000-src)<=2000000000);ix=np.flatnonzero(ok)
  for j in ix[::max(1,len(ix)//20)][:20]:
   bid=b['bids'][int(j)].as_py()[0];ask=b['asks'][int(j)].as_py()[0];bp=float(bid['price_usdt']);ap=float(ask['price_usdt']);bq=float(bid['quantity_btc']);aq=float(ask['quantity_btc']);v=mmap[(int(clock[j])-1625097600000)//100]
   if bp>0 and ap>bp and bq>0 and aq>0 and np.isfinite(v):
    if abs(v-(bp+ap)/2)>1e-8:raise AssertionError((m,i,int(clock[j]),v,bp,ap))
    checked+=1
 if checked<10:raise ValueError('not enough source rows '+m)
 print('SOURCE_MONTH_PASS',m,'checked',checked,flush=True)
