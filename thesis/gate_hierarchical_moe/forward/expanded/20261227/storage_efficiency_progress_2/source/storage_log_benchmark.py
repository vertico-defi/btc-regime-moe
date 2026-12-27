"""Estimate lossless operational-log size from permitted guard metadata only."""
import datetime,hashlib,json,os,sys,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python'
def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 rows=[]
 with (ROOT/'logs/health.jsonl').open() as f:
  for line in f:
   x=json.loads(line)
   if x.get('task')!='stress_cohorts' or x.get('state') not in ('running','paused') or not isinstance(x.get('sample'),dict):continue
   sample=x['sample'];utc=int(datetime.datetime.fromisoformat(x['utc']).timestamp()*1000);alerts=sample.get('alerts',[])
   row={'utc_ms':utc,'sample':sample,'legacy_missed':sample.get('legacy_missed_slots'),'legacy_reconnects':sample.get('legacy_reconnects'),'allow_new':not alerts,'draining':False,'alerts':alerts};rows.append((json.dumps(row,sort_keys=True,allow_nan=False)+'\n').encode())
 if len(rows)<100:raise ValueError('insufficient guard metadata samples')
 total=sum(map(len,rows));compressed=0;h=hashlib.sha256();restored=hashlib.sha256()
 for start in range(0,len(rows),256):
  raw=b''.join(rows[start:start+256]);packed=zlib.compress(raw,6);copy=zlib.decompress(packed)
  if copy!=raw:raise ValueError('operational log round trip')
  h.update(raw);restored.update(copy);compressed+=len(packed)+64
 if h.digest()!=restored.digest():raise ValueError('operational log digest mismatch')
 result={'status':'pass_synthetic_operational_log_size_estimate_only','samples':len(rows),'uncompressed_bytes':total,'lossless_segment_bytes_with_64_byte_headers':compressed,'uncompressed_bytes_per_day_at_2_seconds':total/len(rows)*43200,'compressed_bytes_per_day_at_2_seconds':compressed/len(rows)*43200,'source_sha256':h.hexdigest(),'reconstructed_sha256':restored.hexdigest(),'limitations':['Estimate uses existing guard operational metadata to model the periodic health stream, not actual production logs.','Feed reconnect events, process events, viewer output and burst behavior are excluded.','Compression is a local prototype; lossless sealed-segment recovery is not integrated into the live writer.']};out=ROOT/'receipts/SYNTHETIC_LOG_STORAGE_ESTIMATE.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({k:v for k,v in result.items() if k!='limitations'},sort_keys=True))
if __name__=='__main__':main()
