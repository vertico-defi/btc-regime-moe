"""Experimental lossless codecs for synthetic storage benchmarks only.

These functions do not alter the production journal or its recovery rules.
"""
import json,zlib

def _put(n):
 if type(n) is not int or n<0:raise ValueError('invalid unsigned integer')
 out=bytearray()
 while n>=128:out.append((n&127)|128);n>>=7
 out.append(n);return bytes(out)
def _get(buf,pos):
 value=0;shift=0
 while True:
  if pos>=len(buf) or shift>126:raise ValueError('invalid varint')
  b=buf[pos];pos+=1;value|=(b&127)<<shift
  if b<128:return value,pos
  shift+=7
def _signed(n):return 2*n if n>=0 else -2*n-1
def _unsign(n):return n//2 if n%2==0 else -(n//2)-1

def pack_market(rows):
 rows=list(rows)
 if not rows:raise ValueError('empty market block')
 data=bytearray(b'GMS1');data+=_put(len(rows));data+=_put(rows[0][0]);last=rows[0][0]
 for row in rows:
  if len(row)!=8:raise ValueError('unexpected market schema')
  t,exchange,receive,*fields=row
  if type(t) is not int or t<last:raise ValueError('market clock not ordered')
  data+=_put(t-last);last=t
  for value in (exchange,receive):
   if value is not None and type(value) is not int:raise ValueError('invalid timestamp')
   data+=_put(0 if value is None else _signed(value-t)+1)
  for value in fields:
   if value is None:data+=b'\0';continue
   if not isinstance(value,str):raise ValueError('market fields must preserve text exactly')
   b=value.encode('utf-8');data+=_put(len(b)+1);data+=b
 return zlib.compress(bytes(data),6)

def unpack_market(blob):
 data=zlib.decompress(blob)
 if not data.startswith(b'GMS1'):raise ValueError('market codec identity')
 n,pos=_get(data,4);first,pos=_get(data,pos);last=first;out=[]
 for _ in range(n):
  delta,pos=_get(data,pos);t=last+delta;last=t;times=[]
  for _ in range(2):
   v,pos=_get(data,pos);times.append(None if v==0 else t+_unsign(v-1))
  fields=[]
  for _ in range(5):
   length,pos=_get(data,pos)
   if length==0:fields.append(None);continue
   end=pos+length-1
   if end>len(data):raise ValueError('truncated market string')
   fields.append(data[pos:end].decode('utf-8'));pos=end
  out.append((t,*times,*fields))
 if pos!=len(data):raise ValueError('trailing market bytes')
 return out

def pack_event(compressed,account):
 raw=zlib.decompress(compressed);event=json.loads(raw);cohort,policy=json.loads(account)
 if event.get('account')!=account or event.get('cohort')!=cohort or event.get('policy')!=policy:raise ValueError('event identity mismatch')
 for key in ('account','cohort','policy'):del event[key]
 return zlib.compress(json.dumps(event,sort_keys=True,separators=(',',':'),allow_nan=False).encode(),6)
def unpack_event(blob,account):
 event=json.loads(zlib.decompress(blob));cohort,policy=json.loads(account)
 if {'account','cohort','policy'} & event.keys():raise ValueError('duplicate event identity')
 event.update(account=account,cohort=cohort,policy=policy)
 return json.dumps(event,sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def pack_decision(compressed,ids,aliases):
 return pack_decision_raw(zlib.decompress(compressed),ids,aliases)

def pack_decision_raw(raw,ids,aliases):
 if not isinstance(raw,bytes):raise ValueError('decision must be canonical bytes')
 obj=json.loads(raw);pred=obj.pop('predictions');intents=obj.pop('prepared_entry_intents');rows=[]
 for key,value in pred.items():
  if key not in ids:raise ValueError('unknown model identity')
  source=aliases.get(key)
  if source in pred and source in ids and json.dumps(pred[source],sort_keys=True,separators=(',',':'),allow_nan=False)==json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False):rows.append([ids[key],ids[source]])
  else:rows.append([ids[key],value])
 out={'version':1,'other':obj,'predictions':sorted(rows,key=lambda x:x[0]),'intents':{cohort:sorted([[ids[k],v] for k,v in values.items()],key=lambda x:x[0]) for cohort,values in intents.items()}}
 return zlib.compress(json.dumps(out,sort_keys=True,separators=(',',':'),allow_nan=False).encode(),6)

def unpack_decision(blob,names):
 obj=json.loads(zlib.decompress(blob))
 if set(obj)!={'version','other','predictions','intents'} or obj['version']!=1:raise ValueError('decision codec identity')
 result=obj['other'];pred={};deferred=[]
 for ident,value in obj['predictions']:
  key=names[ident]
  if key in pred:raise ValueError('duplicate prediction')
  if type(value) is int:deferred.append((key,value))
  elif isinstance(value,dict):pred[key]=value
  else:raise ValueError('invalid prediction encoding')
 for key,source in deferred:
  if key in pred or names[source] not in pred:raise ValueError('invalid prediction alias')
  pred[key]=pred[names[source]]
 result['predictions']=pred;result['prepared_entry_intents']={cohort:{names[k]:v for k,v in rows} for cohort,rows in obj['intents'].items()}
 return json.dumps(result,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
