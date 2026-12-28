"""Synthetic-only versioned codec experiment; no publisher, keys or network."""
import importlib.util,math,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];ROSTER=('VOL','NET','FIX','GATE','REG');SIZE=32+5*68;NULL=-(1<<63)
spec=importlib.util.spec_from_file_location('legacy_codec_fixture_only',ROOT.parent/'solana_research_publisher/codec.py');legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
FIELDS=('equity','initial_equity','realized_pnl','unrealized_pnl','cumulative_return','max_drawdown')
def encode_fixture(snapshot):
 if snapshot.get('synthetic_fixture') is not True or snapshot.get('schema_version')!=2 or snapshot.get('portfolio_count')!=5:raise ValueError('synthetic five-account fixture required')
 rows=snapshot.get('portfolios');source=snapshot.get('source_timestamp_ms');captured=snapshot.get('snapshot_timestamp_ms');inference=snapshot.get('last_inference_ms') or 0
 if not isinstance(rows,list) or [x.get('model_id') for x in rows]!=list(ROSTER) or any(type(x) is not int for x in (source,captured,inference)) or source<=0 or captured<source or inference<0 or inference>captured:raise ValueError('invalid fixture roster or clock')
 out=bytearray(struct.pack('<BB6xqqq',2,5,source,captured,inference))
 for i,row in enumerate(rows):
  if type(row.get('position')) is not int or row['position'] not in (-1,0,1) or type(row.get('upstream_seed')) is not int or row['upstream_seed']!=42:raise ValueError('invalid fixture identity')
  for k in ('trades','turnover'):
   if type(row.get(k)) is not int or not 0<=row[k]<2**32:raise ValueError('invalid fixture count')
  status={'available':0,'stale':1,'unavailable':2}.get(row.get('status'))
  if status is None:raise ValueError('invalid fixture status')
  if type(row.get('initial_equity')) not in (int,float) or row['initial_equity']!=10000 or (status!=2 and row.get('equity') is None):raise ValueError('invalid fixture equity')
  last=row.get('last_inference_ms') or 0
  if type(last) is not int or not 0<=last<=captured:raise ValueError('invalid fixture inference time')
  if any(row[k] is not None and (type(row[k]) not in (int,float) or not math.isfinite(row[k])) for k in FIELDS):raise ValueError('invalid fixture value')
  vals=[legacy.fixed(row[k]) for k in FIELDS];out.extend(struct.pack('<BBbB6qIIq',i,row['upstream_seed'],row['position'],status,*vals,row['trades'],row['turnover'],last))
 if len(out)!=SIZE:raise AssertionError('fixture encoding size')
 return bytes(out)
def decode_fixture(blob):
 if not isinstance(blob,bytes) or len(blob)!=SIZE:raise ValueError('fixture length')
 version,count,source,captured,inference=struct.unpack_from('<BB6xqqq',blob)
 if version!=2 or count!=5 or blob[2:8]!=bytes(6) or source<=0 or captured<source or inference<0 or inference>captured:raise ValueError('fixture header')
 rows=[]
 for i,key in enumerate(ROSTER):
  idx,seed,pos,status,*v=struct.unpack_from('<BBbB6qIIq',blob,32+i*68)
  if idx!=i or seed!=42 or pos not in (-1,0,1) or status>2 or v[8]<0 or v[8]>captured or v[1]!=10_000_000_000 or (status!=2 and v[0]==NULL):raise ValueError('fixture row')
  nums=[None if n==NULL else n/1_000_000 for n in v[:6]];rows.append({'model_id':key,'upstream_seed':seed,'position':pos,'status':('available','stale','unavailable')[status],**dict(zip(FIELDS,nums)),'trades':v[6],'turnover':v[7],'last_inference_ms':v[8] or None})
 return {'schema_version':2,'source_timestamp_ms':source,'snapshot_timestamp_ms':captured,'last_inference_ms':inference or None,'portfolios':rows,'scope':'SYNTHETIC FIXTURE ONLY'}
def decode_versioned_fixture(blob):
 if not isinstance(blob,bytes) or not blob:raise ValueError('empty fixture')
 if blob[0]==1:return legacy.decode(blob)
 if blob[0]==2:return decode_fixture(blob)
 raise ValueError('unsupported version')
