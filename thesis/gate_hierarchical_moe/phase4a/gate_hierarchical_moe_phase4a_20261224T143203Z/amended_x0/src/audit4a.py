"""Additional direct-source audit of missing and duplicate L1 endpoints.

This draft is not yet attached to the extraction supervisor.
"""
import json
from pathlib import Path
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from inputs4a import ROOT
from l1_extract4a_v2 import valid_source_path,STATUSES,sha,STOP

def audit_invalid(month):
 path=ROOT/'l1_projection'/f'{month}.json';receipt=ROOT/'l1_projection'/f'{month}.receipt.json'
 metadata=json.loads(receipt.read_text())
 if sha(path)!=metadata['projection_sha256']:raise ValueError('projection digest changed')
 source,identity=valid_source_path(month)
 if list(identity)!=metadata['source_identity']:raise ValueError('source identity changed')
 data=json.loads(path.read_text());bad=[r for r in data if r['row'] is not None and (not r['row']['valid'] or r['row']['duplicate'])]
 selected=[] if not bad else [bad[int(i)] for i in np.linspace(0,len(bad)-1,min(32,len(bad)),dtype=int)]
 f=pq.ParquetFile(source)
 for i in range(f.num_row_groups):
  g=f.metadata.row_group(i); e=g.column(0).statistics; t=g.column(1).statistics; b=g.column(2).statistics
  if e is None or t is None or not e.has_min_max or not t.has_min_max:raise ValueError('missing row-group clock bounds')
  if e.min<='gate'<=e.max:
   if int(t.max.timestamp()*1000)>=STOP:raise ValueError('grid bound reaches reserved observations')
   if b is None or (not b.has_min_max and b.null_count!=g.num_rows):raise ValueError('missing source-time row-group bounds')
   if b.has_min_max and int(b.max.timestamp()*1000)>=STOP:raise ValueError('source-time bound reaches reserved observations')
 for x in selected:
  expected=x['row']; group=int(expected['source_group']);idx=int(expected['source_row']);t=int(x['utc_ms'])
  tab=f.read_row_group(group,columns=['exchange','grid_ts_utc','last_book_ts_utc','book_status','bids','asks'],use_threads=False).combine_chunks()
  row=tab.slice(idx,1).to_pylist()[0];clock=tab['grid_ts_utc'].cast(pa.int64())[idx].as_py();src=tab['last_book_ts_utc'].cast(pa.int64())[idx].as_py()
  if int(clock)!=t or row['exchange']!='gate' or (src if src is not None else -1)!=expected['source_ns'] or row['book_status']!=expected['status']:
   raise ValueError('invalid endpoint reference mismatch')
  bid=row['bids'][0] if row['bids'] else None;ask=row['asks'][0] if row['asks'] else None
  vals=(bid.get('price_usdt'),bid.get('quantity_btc'),ask.get('price_usdt'),ask.get('quantity_btc')) if bid and ask else (None,)*4
  if [str(v) if v is not None else None for v in vals]!=expected['book']:raise ValueError('invalid endpoint book mismatch')
  if not expected['duplicate']:
   valid=(row['book_status'] in STATUSES and src is not None and 0<=t*1000000-src<=2_000_000_000 and all(v is not None and v.is_finite() and v>0 for v in vals) and vals[0]<vals[2])
   if valid:raise ValueError('invalid endpoint independently appears valid')
  else:
   # Duplicate proof must scan all candidate row groups, including boundary groups.
   matches=0
   for i in range(f.num_row_groups):
    g=f.metadata.row_group(i);e=g.column(0).statistics;ts=g.column(1).statistics
    if not e or not ts or not e.has_min_max or not ts.has_min_max:raise ValueError('missing row-group bounds')
    if e.min<='gate'<=e.max and int(ts.min.timestamp()*1000)<=t<=int(ts.max.timestamp()*1000):
     q=f.read_row_group(i,columns=['exchange','grid_ts_utc'],use_threads=False).combine_chunks()
     clock=q['grid_ts_utc'].cast(pa.int64()).to_numpy(); exchange=q['exchange'].to_pylist()
     matches+=sum(int(clock[j]==t and exchange[j]=='gate') for j in range(len(clock)))
   if matches<2:raise ValueError('duplicate did not reproduce')
 if valid_source_path(month)[1]!=identity:raise ValueError('source changed during audit')
 return {'month':month,'invalid_candidates':len(bad),'independent_invalid_examples':len(selected),'status':'pass_additional_sample'}
