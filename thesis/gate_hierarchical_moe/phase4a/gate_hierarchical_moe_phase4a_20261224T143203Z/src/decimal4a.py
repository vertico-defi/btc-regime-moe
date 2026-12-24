"""Bounded decimal source lookup for ambiguous historical price barriers."""
from collections import OrderedDict
from datetime import datetime,timezone
from decimal import localcontext
import pyarrow as pa
import pyarrow.parquet as pq
from inputs4a import EX
from grid4a import BASE,STOP

class DecimalMidpoint:
 def __init__(self,max_groups=8):self.files={};self.groups=OrderedDict();self.max_groups=max_groups
 def midpoint(self,ms):
  if not BASE<=ms<STOP:raise ValueError('decimal timestamp crosses historical boundary')
  month=datetime.fromtimestamp(ms/1000,timezone.utc).strftime('%Y-%m')
  if month not in self.files:
   path=EX.parent/'orderbooks_100ms_top50'/f'BTCUSDT_spot_orderbook_100ms_top50_{month}.parquet';f=pq.ParquetFile(path);items=[]
   for i in range(f.num_row_groups):
    g=f.metadata.row_group(i);e=g.column(0).statistics;t=g.column(1).statistics;s=g.column(2).statistics
    if e is None or t is None or not e.has_min_max or not t.has_min_max:raise ValueError('unbounded historical row group')
    if e.min<='gate'<=e.max:
     lo=int(t.min.timestamp()*1000);hi=int(t.max.timestamp()*1000)
     if lo<BASE or hi>=STOP or s is None or (not s.has_min_max and s.null_count!=g.num_rows) or (s.has_min_max and int(s.max.timestamp()*1000)>=STOP):raise ValueError('row-group bounds cross reserved period')
     items.append((lo,hi,i))
   st=path.stat();self.files[month]=(f,items,(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns),path)
  f,items,ident,path=self.files[month];st=path.stat()
  if (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)!=ident:raise ValueError('decimal source changed')
  found=[]
  for lo,hi,i in items:
   if not lo<=ms<=hi:continue
   key=(month,i)
   if key not in self.groups:
    self.groups[key]=f.read_row_group(i,columns=['exchange','grid_ts_utc','last_book_ts_utc','book_status','bids','asks'],use_threads=False).combine_chunks()
    if len(self.groups)>self.max_groups:self.groups.popitem(last=False)
   q=self.groups[key];self.groups.move_to_end(key);cl=q['grid_ts_utc'].cast(pa.int64()).to_numpy();ex=q['exchange'].to_pylist()
   for j in (k for k in range(len(cl)) if cl[k]==ms and ex[k]=='gate'):
    src=q['last_book_ts_utc'].cast(pa.int64())[j].as_py();status=q['book_status'][j].as_py();bid=q['bids'][j].as_py()[0];ask=q['asks'][j].as_py()[0]
    if src is None or status not in ('valid_50','slice_20','partial_depth','uncertain_depth') or not 0<=ms*1000000-src<=2000000000:raise ValueError('invalid decimal source')
    bp,bq,ap,aq=bid['price_usdt'],bid['quantity_btc'],ask['price_usdt'],ask['quantity_btc']
    if not (bp>0 and ap>bp and bq>0 and aq>0):raise ValueError('invalid decimal book')
    with localcontext() as c:c.prec=60;found.append((bp+ap)/2)
  if len(found)!=1:raise ValueError('ambiguous decimal source')
  return found[0]
 def direction(self,a,b):
  if not BASE<=a<b<STOP:raise ValueError('decimal request outside historical boundary')
  with localcontext() as c:
   c.prec=60;x=self.midpoint(a);y=self.midpoint(b)
   return 1 if 200*y>=201*x else (-1 if 200*y<=199*x else 0)
