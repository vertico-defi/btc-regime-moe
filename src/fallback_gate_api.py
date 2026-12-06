"""Resume recent Gate public trades, preserving the frozen archive-side encoding."""
import argparse,concurrent.futures,csv,datetime,gzip,hashlib,json,os,threading,time
from decimal import Decimal
from pathlib import Path
import requests
ROOT=Path('runs/fallback_confirmation');OUT=ROOT/'raw/gate_api';URL='https://api.gateio.ws/api/v4/spot/trades';local=threading.local()
def session():
 if not hasattr(local,'s'):local.s=requests.Session()
 return local.s
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--workers',type=int,default=4);a=p.parse_args();OUT.mkdir(parents=True,exist_ok=True);start=int(datetime.datetime(2026,12,1,tzinfo=datetime.timezone.utc).timestamp());end=int(datetime.datetime(2026,12,4,0,1,tzinfo=datetime.timezone.utc).timestamp());windows=[(s,min(s+900,end)) for s in range(start,end,900)]
 def fetch(w):
  lo,hi=w;path=OUT/f'{lo}-{hi}.csv.gz';meta=path.with_name(path.name+'.json')
  if path.exists() and meta.exists():
   info=json.loads(meta.read_text())
   if sha(path)==info['sha256']:return info
  records={};page=1
  while True:
   for attempt in range(6):
    try:
     r=session().get(URL,params={'currency_pair':'BTC_USDT','from':lo-1,'to':hi+1,'limit':1000,'page':page},timeout=(12,45));r.raise_for_status();rows=r.json()
     if not isinstance(rows,list):raise ValueError('unexpected API response')
     break
    except (requests.RequestException,ValueError):
     if attempt==5:raise
     local.s=requests.Session();time.sleep(min(2**attempt,16))
   for x in rows:
    ts=Decimal(x['create_time_ms'])/1000;side=x['side'];seq=int(x['sequence_id']);price=Decimal(str(x['price']));qty=Decimal(str(x['amount']))
    if side not in ('buy','sell') or seq<=0 or price<=0 or qty<=0:raise ValueError('invalid public trade field')
    if not lo<=ts<hi:continue
    # The historical CSV used by the frozen model is opposite to API taker side on the audited overlap.
    row=(format(ts,'f'),str(seq),format(price,'f'),format(qty,'f'),'1' if side=='buy' else '2');old=records.setdefault(seq,row)
    if old!=row:raise ValueError('conflicting duplicate market sequence ID')
   if len(rows)<1000:break
   page+=1
   if page>100:raise ValueError('API pagination limit reached before exhaustion')
  tmp=path.with_name(path.name+'.part')
  with gzip.open(tmp,'wt',newline='') as f:
   writer=csv.writer(f);writer.writerows(records[k] for k in sorted(records))
  digest=sha(tmp);tmp.replace(path);info={'start_s':lo,'end_s':hi,'count':len(records),'pages':page,'sha256':digest,'first_id':min(records) if records else None,'last_id':max(records) if records else None};meta.write_text(json.dumps(info,indent=2)+'\n');return info
 failures=[];results=[]
 with concurrent.futures.ThreadPoolExecutor(a.workers) as pool:
  futs={pool.submit(fetch,w):w for w in windows}
  for f in concurrent.futures.as_completed(futs):
   try:r=f.result();results.append(r);print('api_window',r['start_s'],r['end_s'],'trades',r['count'],flush=True)
   except Exception as e:failures.append({'window':futs[f],'error':str(e)});print('api_window_failed',futs[f],type(e).__name__,str(e)[:160],flush=True)
 if failures:(ROOT/'gate-api-failures.json').write_text(json.dumps(failures,indent=2)+'\n');raise SystemExit('Gate API windows incomplete')
 # Market sequence IDs are contiguous across the verified November archive and all API windows.
 ids=[]
 for w in windows:
  pth=OUT/f'{w[0]}-{w[1]}.csv.gz'
  with gzip.open(pth,'rt',newline='') as f:
   for row in csv.reader(f):ids.append(int(row[1]))
 ids.sort();assert len(ids)==len(set(ids)) and ids and ids[0]==235747659 and all(b==a+1 for a,b in zip(ids,ids[1:])), 'Gate API trade sequence gap or November boundary mismatch'
 result={'window_count':len(windows),'trade_count':len(ids),'first_sequence_id':ids[0],'last_sequence_id':ids[-1],'sequence_gaps':0,'archive_encoding':'API taker buy maps to archive side 1, taker sell maps to archive side 2, matching sampled November overlap','qualification':'December archive not yet published; cross-source side equivalence is inferred from November overlap and must be revisited if exchange convention changed'};(ROOT/'gate-api-quality.json').write_text(json.dumps(result,indent=2)+'\n');print('phase=gate_api_trade_sequence_validated',json.dumps(result),flush=True)
if __name__=='__main__':main()
