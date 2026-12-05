"""Resume checksum-verified public Gate hourly downloads for prespecified windows."""
import argparse,concurrent.futures as cf,hashlib,json,sys,time
from datetime import datetime,timedelta
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'gate_history'))
from archive import ROOT as BASE,inventory_rows,month_lock,atomic_json,HOST,BUCKET
STARTS=['2025-09-26','2026-06-02','2026-06-27']
OUT=Path('runs/native_signal_compare');OUT.mkdir(parents=True,exist_ok=True)
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=4);a=p.parse_args();rows=inventory_rows();hashes={v:k for k,v in (x.split('  ',1) for x in (BASE/'SHA256SUMS').read_text().splitlines())};hours=sorted({(datetime.fromisoformat(d)-timedelta(hours=1)+timedelta(hours=i)).strftime('%Y%m%d%H') for d in STARTS for i in range(74)});manifest=[]
 for hour in hours:
  row=rows.get(hour)
  if row is None:manifest.append(dict(hour=hour,error='missing inventory entry'));continue
  key=row['key'];expected=hashes.get('source/'+key);manifest.append(dict(hour=hour,key=key,url=BUCKET+key,fallback_url=HOST+key,size=int(row['size']),etag=row['etag'],sha256=expected))
 (OUT/'download-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
 def fetch(r):
  if r.get('error') or not r.get('sha256'):return r['hour']+' missing inventory or historical SHA256'
  key=r['key'];path=BASE/'source'/key;part=path.with_name(path.name+'.native-study.part');path.parent.mkdir(parents=True,exist_ok=True);stripe=int(hashlib.sha256(key.encode()).hexdigest()[:4],16)%1024
  with month_lock('download',str(stripe)):
   if path.exists() and path.stat().st_size==r['size'] and sha(path)==r['sha256']:return r['hour']+' verified existing'
   for attempt in range(4):
    try:
     offset=part.stat().st_size if part.exists() else 0
     if offset>r['size']:part.unlink();offset=0
     if offset<r['size']:
      with requests.get(r['url'] if attempt%2==0 else r['fallback_url'],headers={'Range':f'bytes={offset}-'} if offset else {},stream=True,timeout=(15,90)) as res:
       res.raise_for_status()
       if res.headers.get('ETag','').strip('"')!=r['etag']:raise ValueError('ETag differs from original inventory')
       if offset and res.status_code!=206:offset=0
       with part.open('ab' if offset else 'wb') as f:
        for b in res.iter_content(512*1024):
         if b:f.write(b)
     if part.stat().st_size!=r['size']:raise ValueError('size mismatch')
     if sha(part)!=r['sha256']:
      part.unlink();raise ValueError('original SHA256 mismatch')
     part.replace(path);atomic_json(BASE/'verified'/(key+'.json'),dict(key=key,size=r['size'],etag=r['etag'],sha256=r['sha256'],mtime_ns=path.stat().st_mtime_ns));return r['hour']+' verified downloaded'
    except (requests.RequestException,ValueError,OSError) as e:
     if attempt==3:return r['hour']+' FAILED '+repr(e)
     time.sleep(2**attempt)
 with cf.ThreadPoolExecutor(a.workers) as pool:
  result=[]
  for v in pool.map(fetch,manifest):result.append(v);print(v,flush=True)
 (OUT/'download-status.json').write_text(json.dumps(result,indent=2)+'\n');print('phase=downloads_complete verified=',sum(' verified ' in x for x in result),'of',len(result),flush=True)
if __name__=='__main__':main()
