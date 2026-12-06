"""One low-bandwidth resumable public Gate ETH archive download at a time."""
import hashlib,json,subprocess,time
from pathlib import Path
import pandas as pd
ROOT=Path('runs/liquidity_eth/eth_raw');ROOT.mkdir(parents=True,exist_ok=True)
def digest(path,method):
 h=hashlib.new(method)
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
for date in pd.date_range('2024-10-01','2026-06-01',freq='MS'):
 month=date.strftime('%Y%m');url=f'https://gateio-public-data.s3.ap-northeast-1.amazonaws.com/spot/deals/{month}/ETH_USDT-{month}.csv.gz';dest=ROOT/(month+'.csv.gz');receipt=ROOT/(month+'.json')
 if dest.exists() and receipt.exists():
  m=json.loads(receipt.read_text())
  if dest.stat().st_size==m['size'] and digest(dest,'sha256')==m['sha256']:print('reuse',month,flush=True);continue
  raise RuntimeError(f'existing archive failed receipt {month}')
 print('phase=eth_download month='+month,flush=True)
 try:
  r=subprocess.run(['curl','-fsSI','--max-time','60',url],capture_output=True,text=True,check=True);headers={x.split(':',1)[0].lower():x.split(':',1)[1].strip() for x in r.stdout.splitlines() if ':' in x};size=int(headers['content-length']);etag=headers['etag'].strip('"').lower();part=ROOT/(month+'.partial')
  subprocess.run(['curl','-fSL','--retry','8','--retry-delay','10','--connect-timeout','30','--limit-rate','32k','-C','-','-o',str(part),url],check=True)
  assert part.stat().st_size==size,(month,'size');assert len(etag)==32 and digest(part,'md5')==etag,(month,'etag');sha=digest(part,'sha256');part.replace(dest);receipt.write_text(json.dumps({'url':url,'size':size,'sha256':sha,'etag':etag},indent=2)+'\n');print(json.dumps({'phase':'eth_download_done','month':month,'size':size,'sha256':sha}),flush=True)
 except Exception as e:print('phase=eth_download_error',month,str(e),flush=True);raise
print('phase=eth_download_complete',flush=True)
