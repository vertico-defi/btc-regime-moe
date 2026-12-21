"""On-demand authoritative Decimal midpoint for numerically ambiguous barriers."""
from bisect import bisect_right
from collections import OrderedDict
from decimal import Decimal,localcontext
from pathlib import Path
import datetime as dt
import pyarrow as pa,pyarrow.compute as pc,pyarrow.parquet as pq

ROOT=Path(__file__).resolve().parents[1].parent
class DecimalMidpoint:
 def __init__(self,max_groups=8):self.files={};self.groups=OrderedDict();self.max_groups=max_groups
 def _month(self,ms):
  date=dt.datetime.fromtimestamp(ms/1000,dt.timezone.utc);month=date.strftime('%Y-%m')
  if month not in self.files:
   pf=pq.ParquetFile(ROOT/'orderbooks_100ms_top50'/f'BTCUSDT_spot_orderbook_100ms_top50_{month}.parquet');items=[]
   for i in range(pf.num_row_groups):
    g=pf.metadata.row_group(i);ex=g.column(0).statistics;ts=g.column(1).statistics
    if ex and ts and ex.has_min_max and ts.has_min_max and ex.min<='gate'<=ex.max:
     items.append((int(ts.min.timestamp()*1000),int(ts.max.timestamp()*1000),i))
   self.files[month]=(pf,items)
  return month,self.files[month]
 def midpoint(self,ms):
  month,(pf,items)=self._month(int(ms));found=[]
  for lo,hi,i in items:
   if not lo<=ms<=hi:continue
   key=(month,i)
   if key not in self.groups:
    self.groups[key]=pf.read_row_group(i,columns=['exchange','grid_ts_utc','last_book_ts_utc','book_status','bids','asks']).combine_chunks()
    if len(self.groups)>self.max_groups:self.groups.popitem(last=False)
   b=self.groups[key];self.groups.move_to_end(key);cl=b['grid_ts_utc'].cast(pa.int64()).to_numpy();ex=b['exchange'].to_pylist()
   for j in (k for k in range(len(cl)) if cl[k]==ms and ex[k]=='gate'):
    src=b['last_book_ts_utc'][j].as_py();status=b['book_status'][j].as_py();bid=b['bids'][j].as_py()[0];ask=b['asks'][j].as_py()[0]
    if src is None or status not in ('valid_50','slice_20','partial_depth','uncertain_depth'):raise ValueError('invalid book source at '+str(ms))
    source_ns=int(b['last_book_ts_utc'].cast(pa.int64())[j].as_py())
    if not 0<=ms*1000000-source_ns<=2000000000:raise ValueError('stale or future source at '+str(ms))
    bp,bq,ap,aq=bid['price_usdt'],bid['quantity_btc'],ask['price_usdt'],ask['quantity_btc']
    if not (bp>0 and ap>bp and bq>0 and aq>0):raise ValueError('invalid top of book at '+str(ms))
    with localcontext() as c:c.prec=60;found.append((bp+ap)/2)
  if len(found)!=1:raise ValueError('expected one valid gate row at '+str(ms)+' got '+str(len(found)))
  return found[0]
 def direction(self,anchor_ms,current_ms):
  with localcontext() as c:
   c.prec=60;a=self.midpoint(anchor_ms);p=self.midpoint(current_ms)
   return 1 if 200*p>=201*a else (-1 if 200*p<=199*a else 0)
