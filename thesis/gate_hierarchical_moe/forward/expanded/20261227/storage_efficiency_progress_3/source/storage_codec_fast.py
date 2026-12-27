"""Synthetic candidate: decision encoding with lossless zlib level 3."""
import json,zlib

def pack_decision_raw_fast(raw,ids,aliases):
 if not isinstance(raw,bytes):raise ValueError('decision must be canonical bytes')
 obj=json.loads(raw);pred=obj.pop('predictions');intents=obj.pop('prepared_entry_intents');rows=[]
 for key,value in pred.items():
  if key not in ids:raise ValueError('unknown model identity')
  source=aliases.get(key)
  if source in pred and source in ids and json.dumps(pred[source],sort_keys=True,separators=(',',':'),allow_nan=False)==json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False):rows.append([ids[key],ids[source]])
  else:rows.append([ids[key],value])
 out={'version':1,'other':obj,'predictions':sorted(rows,key=lambda x:x[0]),'intents':{cohort:sorted([[ids[k],v] for k,v in values.items()],key=lambda x:x[0]) for cohort,values in intents.items()}}
 return zlib.compress(json.dumps(out,sort_keys=True,separators=(',',':'),allow_nan=False).encode(),3)
