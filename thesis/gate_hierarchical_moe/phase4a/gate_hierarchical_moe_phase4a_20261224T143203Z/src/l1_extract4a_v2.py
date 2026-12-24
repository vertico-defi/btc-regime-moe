"""Bounded one-day L1 provenance pilot. Never treats pilot as production."""
from datetime import datetime,timezone
import calendar
from decimal import Decimal
from pathlib import Path
import hashlib,json,os,time
import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from inputs4a import ROOT,EX
from features4a import book_features

BASE=1625097600000
STOP=1767225600000
START=1672531200000 # 2023-01-01
END=START+86400000
STATUSES={'valid_50','slice_20','partial_depth','uncertain_depth'}
COLS=['exchange','grid_ts_utc','last_book_ts_utc','book_status','bids','asks']

def sha(path):
 h=hashlib.sha256()
 with path.open('rb',buffering=0) as f:
  for b in iter(lambda:f.read(4*1024*1024),b''): h.update(b)
 return h.hexdigest()

def grid_check(month):
 p=EX/'gate_hierarchical_moe'; manifest=p/'RUN_MANIFEST.json'; hashes=p/'data/midpoint_hashes.json'
 if sha(manifest)!='f332fe6bb95e30f32314eaf6e15e6790a3883d88ef8574e8710ac0c361b062bf': raise ValueError('midpoint manifest identity')
 if sha(hashes)!=json.loads(manifest.read_text())['files']['data/midpoint_hashes.json']: raise ValueError('midpoint digest index identity')
 items=json.loads(hashes.read_text())['months']; offset=sum(int(v['bytes']) for k,v in items.items() if k<month); item=items[month]; size=int(item['bytes'])
 if offset+size>(STOP-BASE)//100*8: raise ValueError('month reaches reserved observations')
 path=EX.parent/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat'; h=hashlib.sha256()
 with path.open('rb',buffering=0) as f:
  f.seek(offset); left=size
  while left:
   data=f.read(min(left,4194304))
   if not data: raise ValueError('short midpoint month')
   h.update(data);left-=len(data)
 if h.hexdigest()!=item['sha256']: raise ValueError('midpoint month hash mismatch')
 return path,h.hexdigest()

def valid_source_path(month):
 path=EX.parent/'orderbooks_100ms_top50'/f'BTCUSDT_spot_orderbook_100ms_top50_{month}.parquet'
 return path,tuple(getattr(path.stat(),x) for x in ('st_dev','st_ino','st_size','st_mtime_ns','st_ctime_ns'))

def run(month="2023-01", pilot=True):
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('historical extraction requires resource guard')
 year,mon=map(int,month.split('-'))
 if not (2021<=year<=2025) or (year==2021 and mon!=12) or not 1<=mon<=12: raise ValueError('unauthorized month')
 start=int(datetime(year,mon,1,tzinfo=timezone.utc).timestamp()*1000)
 end=start+calendar.monthrange(year,mon)[1]*86400000
 if not BASE<=start<end<=STOP:raise ValueError('month outside permitted bounds')
 if pilot:
  if month!='2023-01':raise ValueError('pilot period mismatch')
  end=start+86400000
 started=time.monotonic(); grid,gridsha=grid_check(month); source,identity=valid_source_path(month); f=pq.ParquetFile(source)
 groups=[]
 for i in range(f.num_row_groups):
  g=f.metadata.row_group(i);e=g.column(0).statistics;t=g.column(1).statistics
  if e is None or t is None or not e.has_min_max or not t.has_min_max: raise ValueError('missing row-group bounds')
  lo=int(t.min.timestamp()*1000);hi=int(t.max.timestamp()*1000)
  if lo<BASE or hi>=STOP:raise ValueError('row-group outside permitted historical boundary')
  if e.min<='gate'<=e.max and lo<end and hi>=start:
   # Bounds are checked in Parquet metadata before decoding any row-group payload.
   source_time=g.column(2).statistics
   if source_time is None or (not source_time.has_min_max and source_time.null_count!=g.num_rows):
    raise ValueError('missing source-time row-group bounds')
   if source_time.has_min_max and int(source_time.max.timestamp()*1000)>=STOP:
    raise ValueError('row-group source timestamps reach reserved period')
   groups.append(i)
 if not groups:raise ValueError('no bounded row groups found')
 records={};counts={'candidate_rows':0,'valid':0,'invalid':0,'duplicate_times':0,'midpoint_equal':0,'midpoint_both_missing':0,'midpoint_mismatch':0,'previous_minute_features':0}
 for i in groups:
  table=f.read_row_group(i,columns=COLS,use_threads=False).combine_chunks()
  times=table['grid_ts_utc'].cast(pa.int64()).to_numpy(); exchange=np.array(table['exchange'].to_pylist())
  select=np.flatnonzero((times>=start)&(times<end)&(times%60000==0)&(exchange=='gate'))
  if not len(select):continue
  rows=table.take(pa.array(select)).to_pylist(); raw_ns=pc.fill_null(table['last_book_ts_utc'].cast(pa.int64()),-1).to_numpy()[select]
  for j,row in enumerate(rows):
   t=int(times[select[j]]); counts['candidate_rows']+=1
   if t in records:
    records[t]['duplicate']=True;continue
   src=int(raw_ns[j]); bid=row['bids'][0] if row['bids'] else None;ask=row['asks'][0] if row['asks'] else None
   vals=(bid.get('price_usdt'),bid.get('quantity_btc'),ask.get('price_usdt'),ask.get('quantity_btc')) if bid and ask else (None,)*4
   ok=(row['book_status'] in STATUSES and 0<=t*1000000-src<=2_000_000_000 and all(x is not None and x.is_finite() and x>0 for x in vals) and vals[0]<vals[2])
   records[t]={'valid':bool(ok),'duplicate':False,'source_ns':src,'status':row['book_status'],'book':[str(v) if v is not None else None for v in vals], 'source_group':i,'source_row':int(select[j])}
 if valid_source_path(month)[1]!=identity:raise ValueError('source changed during scan')
 rows=[]
 with grid.open('rb',buffering=0) as midpoint:
  for t in range(start,end,60000):
   row=records.get(t);duplicate=bool(row and row['duplicate']);ok=bool(row and row['valid'] and not duplicate)
   counts['duplicate_times']+=int(duplicate);counts['valid']+=int(ok);counts['invalid']+=int(not ok)
   midpoint.seek((t-BASE)//100*8); data=midpoint.read(8)
   if len(data)!=8:raise ValueError('short bounded grid read')
   g=float(np.frombuffer(data,dtype='<f8')[0])
   if ok:
    vals=[Decimal(x) for x in row['book']];m=(float(vals[0])+float(vals[2]))/2
    if np.isfinite(g) and m==g:counts['midpoint_equal']+=1
    else:counts['midpoint_mismatch']+=1
   elif np.isnan(g):counts['midpoint_both_missing']+=1
   else:counts['midpoint_mismatch']+=1
   prior=records.get(t-60000)
   if ok and prior and prior['valid'] and not prior['duplicate']:
    book_features(row['book'],prior['book']);counts['previous_minute_features']+=1
   rows.append({'utc_ms':t,'row':row})
 if counts['midpoint_mismatch']:raise ValueError(f'midpoint mismatches: {counts["midpoint_mismatch"]}')
 # Independently decode 32 deterministic valid snapshots by direct Arrow scalar access.
 good=[(t,r) for t,r in sorted(records.items()) if r['valid'] and not r['duplicate']]
 if len(good)<32:raise ValueError('insufficient valid endpoints for independent checks')
 positions=np.linspace(0,len(good)-1,32,dtype=int)
 for k in positions:
  t,expected=good[int(k)]; ix=expected['source_row']
  ref=f.read_row_group(expected['source_group'],columns=COLS,use_threads=False).combine_chunks()
  row=ref.slice(ix,1).to_pylist()[0]
  rawtime=int(ref['grid_ts_utc'].cast(pa.int64())[ix].as_py())
  src=ref['last_book_ts_utc'].cast(pa.int64())[ix].as_py()
  bid=row['bids'][0];ask=row['asks'][0]
  actual=[str(bid['price_usdt']),str(bid['quantity_btc']),str(ask['price_usdt']),str(ask['quantity_btc'])]
  if rawtime!=t or row['exchange']!='gate' or row['book_status']!=expected['status'] or src!=expected['source_ns'] or actual!=expected['book'] or not 0<=t*1000000-src<=2_000_000_000:
   raise ValueError('independent source decoding mismatch')
 if valid_source_path(month)[1]!=identity:raise ValueError('source changed during reference verification')
 out=(ROOT/'pilot'/'l1_one_day_v2.json') if pilot else (ROOT/'l1_projection'/f'{month}.json')
 out.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 tmp=out.with_suffix('.tmp');payload=json.dumps(rows,sort_keys=True,separators=(',',':')).encode()
 with tmp.open('wb') as stream:stream.write(payload);stream.flush();os.fsync(stream.fileno())
 os.replace(tmp,out)
 result={'status':'pass_bounded_pilot' if pilot else 'pass_month','scope':'one UTC day' if pilot else 'one calendar month','month':month,'independent_snapshots':32,'row_groups':len(groups),'counts':counts,'grid_month_sha256':gridsha,'projection_sha256':hashlib.sha256(payload).hexdigest(),'source_identity':identity,'elapsed_s':round(time.monotonic()-started,3)}
 from pipeline4a import atomic
 atomic('pilot/l1_one_day_v2_receipt.json' if pilot else f'l1_projection/{month}.receipt.json',result)
 print(json.dumps(result),flush=True)
 return result
