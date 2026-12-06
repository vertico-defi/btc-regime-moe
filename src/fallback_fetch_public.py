"""Resume only public inputs for the frozen November confirmation candidate."""
import argparse,concurrent.futures,datetime,hashlib,json,os,threading,time,xml.etree.ElementTree as ET
from pathlib import Path
import requests
ROOT=Path('runs/fallback_confirmation');RAW=ROOT/'raw';S3='https://gateio-public-data.s3.ap-northeast-1.amazonaws.com/';OKX='https://static.okx.com/cdn/okx/match/orderbook/pro/L2/400lv/daily/'
local=threading.local()
def session():
 if not hasattr(local,'s'):local.s=requests.Session()
 return local.s
def list_prefix(prefix):
 params={'list-type':'2','prefix':prefix};out={}
 while True:
  for attempt in range(7):
   try:
    r=session().get(S3,params=params,timeout=(15,60));r.raise_for_status();x=ET.fromstring(r.content);assert x.findtext('{*}Prefix')==prefix;break
   except (requests.RequestException,ET.ParseError):
    if attempt==6:raise
    local.s=requests.Session();print('retry_listing',prefix,attempt+1,flush=True);time.sleep(min(2**attempt,16))
  for e in x.findall('{*}Contents'):out[e.findtext('{*}Key')]={'size':int(e.findtext('{*}Size')),'etag':e.findtext('{*}ETag').strip('"')}
  if x.findtext('{*}IsTruncated')=='false':return out
  params['continuation-token']=x.findtext('{*}NextContinuationToken')
def probe(day):
 compact=day.strftime('%Y%m%d');iso=day.isoformat();url=f'{OKX}{compact}/BTC-USDT-L2orderbook-400lv-{iso}.tar.gz'
 for attempt in range(4):
  try:r=session().get(url,headers={'Range':'bytes=0-0'},timeout=(15,45),stream=True);break
  except requests.RequestException:
   if attempt==3:return {'kind':'okx_book','day':iso,'url':url,'status':'probe_failed','size':None,'etag':''}
   time.sleep(2**attempt)
 status=r.status_code;cr=r.headers.get('Content-Range');etag=r.headers.get('ETag','').strip('"');r.close()
 if status!=206 or not cr or '/' not in cr:return {'kind':'okx_book','day':iso,'url':url,'status':f'HTTP {status}','size':None,'etag':etag}
 return {'kind':'okx_book','day':iso,'url':url,'status':'available','size':int(cr.rsplit('/',1)[1]),'etag':etag}
def probe_trades(day):
 compact=day.strftime('%Y%m%d');iso=day.isoformat();url=f'https://static.okx.com/cdn/okex/traderecords/trades/daily/{compact}/BTC-USDT-trades-{iso}.zip?v=1001'
 for attempt in range(4):
  try:r=session().get(url,headers={'Range':'bytes=0-0'},timeout=(15,45),stream=True);break
  except requests.RequestException:
   if attempt==3:return {'kind':'okx_trades','day':iso,'url':url,'status':'probe_failed','size':None,'etag':''}
   time.sleep(2**attempt)
 status=r.status_code;cr=r.headers.get('Content-Range');etag=r.headers.get('ETag','').strip('"');r.close()
 if status!=206 or not cr or '/' not in cr:return {'kind':'okx_trades','day':iso,'url':url,'status':f'HTTP {status}','size':None,'etag':etag}
 return {'kind':'okx_trades','day':iso,'url':url,'status':'available','size':int(cr.rsplit('/',1)[1]),'etag':etag}
def digest(p,alg='sha256'):
 h=hashlib.new(alg)
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=4);p.add_argument('--inventory-only',action='store_true');p.add_argument('--start',default='2026-11-01');a=p.parse_args();RAW.mkdir(parents=True,exist_ok=True);start=datetime.datetime.fromisoformat(a.start).replace(tzinfo=datetime.timezone.utc);assert datetime.datetime(2026,11,1,tzinfo=datetime.timezone.utc)<=start<=datetime.datetime(2026,12,17,tzinfo=datetime.timezone.utc);hours=[start-datetime.timedelta(hours=4)+datetime.timedelta(hours=i) for i in range(4+14*24+1)];objects={}
 for month in sorted({h.strftime('%Y%m') for h in hours}):
  for kind in ['orderbooks','orderbooks_slice']:
   objects.update(list_prefix(f'spot/{kind}/{month}/BTC_USDT-'))
 objects.update(list_prefix('spot/deals/202611/BTC_USDT-202611'));rows=[]
 for hour in hours:
  label=hour.strftime('%Y%m%d%H');month=hour.strftime('%Y%m');keys=[f'spot/orderbooks/{month}/BTC_USDT-{label}.csv.gz',f'spot/orderbooks/{month}/BTC_USDT-{label}.csv',f'spot/orderbooks_slice/{month}/BTC_USDT-{label}.gz'];key=next((x for x in keys if x in objects),None);rows.append({'kind':'gate_book','hour':label,'key':key,'url':S3+key if key else None,'status':'available' if key else 'missing_listing',**(objects[key] if key else {})})
 key='spot/deals/202611/BTC_USDT-202611.csv.gz';rows.append({'kind':'gate_trades','month':'2026-11','key':key if key in objects else None,'url':S3+key if key in objects else None,'status':'available' if key in objects else 'missing_listing',**objects.get(key,{})})
 days=[(start-datetime.timedelta(days=1)+datetime.timedelta(days=i)).date() for i in range(15)]
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  for row in pool.map(probe,days):rows.append(row);print('probe',row['day'],row['status'],flush=True)
 if start>=datetime.datetime(2026,11,20,tzinfo=datetime.timezone.utc):
  trade_days=[datetime.date(2026,11,25)+datetime.timedelta(days=i) for i in range(10)]
  with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
   for row in pool.map(probe_trades,trade_days):rows.append(row);print('probe_trades',row['day'],row['status'],flush=True)
 path=ROOT/'source-manifest.json';path.write_text(json.dumps(rows,indent=2)+'\n');print('phase=source_inventory_complete rows=',len(rows),'unavailable=',sum(x['status']!='available' for x in rows),flush=True)
 if a.inventory_only:return
 def fetch(row):
  if row['status']!='available':return {'source':row.get('hour',row.get('day',row.get('month'))),'status':row['status']}
  name=row.get('key') or (('okx_trades/'+row['day']+'.zip') if row['kind']=='okx_trades' else ('okx/'+row['day']+'.tar.gz'));target=RAW/name;target.parent.mkdir(parents=True,exist_ok=True);receipt=target.with_name(target.name+'.json');part=target.with_name(target.name+'.part');size=row['size'];tag=row['etag']
  if target.is_file() and receipt.is_file():
   info=json.loads(receipt.read_text())
   if target.stat().st_size==size and info.get('etag')==tag and digest(target)==info.get('sha256'):return {'source':name,'status':'reused','sha256':info['sha256']}
  if row.get('key'):
   prior=Path('../data/gate/spot/BTC-USDT/source')/row['key'];prior_receipt=Path('../data/gate/spot/BTC-USDT/verified')/(row['key']+'.json')
   if prior.is_file() and prior_receipt.is_file():
    info=json.loads(prior_receipt.read_text());sha=digest(prior)
    if prior.stat().st_size==size and info.get('etag')==tag and info.get('sha256')==sha:
     if not target.exists():os.link(prior,target)
     receipt.write_text(json.dumps({'sha256':sha,'etag':tag,'size':size,'source':row['url']},indent=2));return {'source':name,'status':'reused','sha256':sha}
  for attempt in range(5):
   try:
    offset=part.stat().st_size if part.exists() else 0
    if offset>size:part.unlink();offset=0
    if offset<size:
     headers={'Range':f'bytes={offset}-','If-Range':'"'+tag+'"'} if offset else {}
     address=row['url']
     if row.get('key') and attempt%2:address='https://download.gatedata.org/'+row['key']
     with session().get(address,headers=headers,stream=True,timeout=(15,90)) as res:
      res.raise_for_status();newtag=res.headers.get('ETag','').strip('"')
      if newtag!=tag:raise ValueError('ETag changed')
      if offset and res.status_code!=206:offset=0
      if not offset and res.status_code!=200:raise ValueError(f'unexpected status {res.status_code}')
      with part.open('ab' if offset else 'wb') as f:
       for chunk in res.iter_content(512*1024):
        if chunk:f.write(chunk)
    if part.stat().st_size!=size:raise ValueError('incomplete object')
    if '-' not in tag and len(tag)==32 and digest(part,'md5')!=tag.lower():part.unlink();raise ValueError('MD5/ETag mismatch')
    sha=digest(part);part.replace(target);receipt.write_text(json.dumps({'sha256':sha,'etag':tag,'size':size,'source':row['url']},indent=2));return {'source':name,'status':'downloaded','sha256':sha}
   except (requests.RequestException,ValueError,OSError) as exc:
    if attempt==4:return {'source':name,'status':'failed','error':str(exc)}
    time.sleep(min(2**attempt,8))
 results=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=a.workers) as pool:
  priority={'gate_trades':0,'okx_trades':1,'okx_book':2,'gate_book':3};futures=[pool.submit(fetch,row) for row in sorted(rows,key=lambda x:priority[x['kind']])]
  for future in concurrent.futures.as_completed(futures):
   result=future.result();results.append(result);print(result['status'],result['source'],result.get('error',''),flush=True)
 (ROOT/'download-status.json').write_text(json.dumps(results,indent=2)+'\n');print('phase=download_complete ok=',sum(x['status'] in ['downloaded','reused'] for x in results),'total=',len(rows),flush=True)
if __name__=='__main__':main()
