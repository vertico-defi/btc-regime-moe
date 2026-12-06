"""Reconstruct isolated OKX books strictly before 30-second UTC decisions."""
import argparse,hashlib,json,sys
from datetime import date
from pathlib import Path
import numpy as np,pandas as pd
project=Path('..').resolve();sys.path.insert(0,str(project/'orderbook_backfill'))
for p in (project/'orderbook_backfill/.venv/lib').glob('python*/site-packages'):sys.path.append(str(p))
import okx_book
from book_writer import Book
ROOT=Path('runs/fallback_confirmation');OUT=ROOT/'okx_books';NS=10**9;STEP=30*NS

def main():
 p=argparse.ArgumentParser();p.add_argument('--day',required=True);a=p.parse_args();day=date.fromisoformat(a.day);path=ROOT/'raw/okx'/(a.day+'.tar.gz');receipt=path.with_name(path.name+'.json')
 if not path.is_file() or not receipt.is_file():raise RuntimeError('OKX archive not yet verified '+a.day)
 with path.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
 if sha!=json.loads(receipt.read_text())['sha256']:raise ValueError('OKX checksum mismatch '+a.day)
 OUT.mkdir(parents=True,exist_ok=True);target=OUT/(a.day+'.parquet');meta=OUT/(a.day+'.json')
 if target.exists() and meta.exists():print('reuse OKX',a.day,flush=True);return
 print('phase=okx_reconstruct',a.day,flush=True);start=pd.Timestamp(a.day,tz='UTC').value;bounds=np.arange(start+STEP,start+86400*NS+1,STEP,dtype='int64');values=[];book=Book('okx');cursor=0;gap=False;stats={'day':a.day,'messages':0,'sequence_ids':0,'previous_sequence_ids':0,'sequence_resets':0,'valid':0,'clock_failed':0,'incomplete_or_crossed':0};original=okx_book.json.loads
 def tracked(raw,*args,**kwargs):
  obj=original(raw,*args,**kwargs)
  if isinstance(obj,dict) and 'action' in obj:
   stats['messages']+=1;stats['sequence_ids']+=int('seqId' in obj);stats['previous_sequence_ids']+=int('prevSeqId' in obj)
  return obj
 def sample(close):
  nonlocal gap
  avail=book.last;valid=book.source is not None and avail is not None and 0<close-avail<=30*NS and book.bids.certain_count()>=20 and book.asks.certain_count()>=20 and not gap
  bid=ask=bq=aq=np.nan
  if valid:
   bp,bv=book.bids.levels.peekitem(-1);ap,av=book.asks.levels.peekitem(0);bid=float(bp);ask=float(ap);bq=float(bv[0]);aq=float(av[0]);valid=bid<ask and min(bid,ask,bq,aq)>0
  if valid:stats['valid']+=1
  elif avail is None or not 0<close-avail<=30*NS:stats['clock_failed']+=1
  else:stats['incomplete_or_crossed']+=1
  values.append({'t':int(close//1000),'ovalid':bool(valid),'omid':(bid+ask)/2,'ospread':ask-bid,'oimb':(bq-aq)/(bq+aq+1e-10),'oage':(close-avail)/NS if avail is not None else np.nan,'obook_us':avail//1000 if avail is not None else np.nan});gap=False
 okx_book.json.loads=tracked
 try:
  with path.open('rb') as f:
   for stamp,mode,payload in okx_book._events400(f,day,start//1_000_000,(start+86400*NS)//1_000_000):
    ns=int(stamp)*1_000_000
    while cursor<len(bounds) and bounds[cursor]<=ns:sample(int(bounds[cursor]));cursor+=1
    if mode=='reset':stats['sequence_resets']+=1;gap=True
    book.apply(int(stamp),mode,payload)
  while cursor<len(bounds):sample(int(bounds[cursor]));cursor+=1
 finally:okx_book.json.loads=original
 assert len(values)==2880;pd.DataFrame(values).to_parquet(target,index=False);stats['bars']=len(values);stats['sequence_qualification']='sequence links checked where both seqId and prevSeqId are supplied; missing fields do not prove continuity';meta.write_text(json.dumps(stats,indent=2)+'\n');print(json.dumps(stats),flush=True)
if __name__=='__main__':main()
