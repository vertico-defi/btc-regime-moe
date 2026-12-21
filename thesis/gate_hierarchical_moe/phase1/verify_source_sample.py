"""Compare a small parquet row sample to the archived 100-ms midpoint cache."""
import numpy as np,pyarrow as pa,pyarrow.compute as pc,pyarrow.parquet as pq
from pathlib import Path
P=Path(__file__).resolve().parent;ROOT=P.parents[1];m='2021-08';base=1627776000000
f=pq.ParquetFile(ROOT/'orderbooks_100ms_top50'/f'BTCUSDT_spot_orderbook_100ms_top50_{m}.parquet')
x=np.memmap(ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64');checked=0
for group in range(f.num_row_groups):
 stats=f.metadata.row_group(group).column(0).statistics
 if stats and stats.has_min_max and not stats.min<='gate'<=stats.max:continue
 b=f.read_row_group(group,columns=['exchange','grid_ts_utc','last_book_ts_utc','book_status','bids','asks']).combine_chunks();clock=b['grid_ts_utc'].cast(pa.int64()).to_numpy();src=pc.fill_null(b['last_book_ts_utc'].cast(pa.int64()),-1).to_numpy();ex=np.array(b['exchange'].to_pylist());state=np.array(b['book_status'].to_pylist());ok=(ex=='gate')&(clock%100==0)&np.isin(state,['valid_50','slice_20','partial_depth','uncertain_depth'])&(src>=0)&(src<=clock*1000000)&((clock*1000000-src)<=2000000000)
 ix=np.flatnonzero(ok)
 if not len(ix):continue
 for j in ix[::max(1,len(ix)//20)][:20]:
  bid=b['bids'][int(j)].as_py()[0];ask=b['asks'][int(j)].as_py()[0];bp=float(bid['price_usdt']);ap=float(ask['price_usdt']);bq=float(bid['quantity_btc']);aq=float(ask['quantity_btc']);v=x[(int(clock[j])-1625097600000)//100]
  if bp>0 and ap>bp and bq>0 and aq>0 and np.isfinite(v):assert abs(v-(bp+ap)/2)<1e-8;checked+=1
 if checked>=10:break
assert checked>=10
print('SOURCE_SAMPLE_PASS',m,'row_group',group,'checked',checked)
