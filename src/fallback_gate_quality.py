"""Reconstruct isolated 30-second Gate inputs and audit cross-hour continuity."""
import argparse,hashlib,json,subprocess,sys,tempfile
from datetime import datetime,timedelta,timezone
from pathlib import Path
import numpy as np,pandas as pd,pyarrow as pa
sys.path.insert(0,str(Path('..').resolve()/'gate_history'))
from bars import book_hour
sys.path.insert(0,str(Path('src').resolve()))
from audit import levels as padded_levels
ROOT=Path('runs/fallback_confirmation');RAW=ROOT/'raw';OUT=ROOT/'gate_books';NS=10**9;STEP=30*NS
EVENT=np.dtype([('t','<i8'),('seq','<i8'),('off','<i8'),('nb','<i4'),('na','<i4'),('epoch','<i4'),('why','<i4')])
def main():
 p=argparse.ArgumentParser();p.add_argument('--day',required=True);p.add_argument('--end-hour',type=int,default=None);p.add_argument('--out',default=str(OUT));a=p.parse_args();day=datetime.fromisoformat(a.day).replace(tzinfo=timezone.utc);warm=a.day=='2026-11-09';boundary=(a.end_hour is not None and a.end_hour<24) or (a.end_hour is None and a.day=='2026-11-24');start=day+timedelta(hours=20 if warm else 0);end=day+timedelta(hours=a.end_hour if a.end_hour is not None else (1 if boundary else 24));manifest=json.loads((ROOT/'source-manifest.json').read_text());available={x['hour']:x for x in manifest if x['kind']=='gate_book' and x.get('key')};first=start if warm else start-timedelta(hours=1);need=[first+timedelta(hours=i) for i in range(int((end-first).total_seconds()//3600)+(0 if boundary else 1))];sources=[]
 for hour in need:
  key=hour.strftime('%Y%m%d%H');meta=available.get(key)
  if not meta:raise RuntimeError('missing Gate listing '+key)
  path=RAW/meta['key'];receipt=path.with_name(path.name+'.json')
  if not path.is_file() or not receipt.is_file():raise RuntimeError('Gate archive not yet verified '+key)
  with path.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
  if sha!=json.loads(receipt.read_text())['sha256']:raise ValueError('Gate checksum mismatch '+key)
  sources.append((hour,path))
 out=Path(a.out);out.mkdir(parents=True,exist_ok=True);target=out/(a.day+'.parquet');metaout=out/(a.day+'.json')
 if target.exists() and metaout.exists():print('reuse Gate',a.day,flush=True);return
 print('phase=gate_reconstruct',a.day,flush=True);tables=[book_hour(path,hour.strftime('%Y%m%d%H')) for hour,path in sources if start<=hour<end];g=pa.concat_tables(tables).to_pandas();cl=pd.to_datetime(g.bar_close,utc=True).astype('int64').to_numpy();assert np.array_equal(cl,np.arange(int(start.timestamp())*NS+STEP,int(end.timestamp())*NS+1,STEP));
 with tempfile.TemporaryDirectory(dir=ROOT) as td:
  tmp=Path(td);listing=tmp/'manifest';listing.write_text(''.join(f'-1\t{path.resolve()}\n' for _,path in sources));args=[str(Path('../studies/gate_archive_opportunities/work/bin/replay').resolve()),str(int(start.timestamp())*NS),str((int(end.timestamp())+3600)*NS),str(tmp/'events'),str(tmp/'levels'),str(tmp/'metrics'),str(listing),'nan','0.1'];native=json.loads(subprocess.check_output(args));ev=np.fromfile(tmp/'events',dtype=EVENT);levels=np.fromfile(tmp/'levels',dtype='float64').reshape(-1,3)
  idx=np.searchsorted(ev['t'],cl,side='left')-1;safe=np.maximum(idx,0);base=ev[safe];quality=(idx>=0)&(base['why']==0)&(base['nb']>0)&(base['na']>0);bp=padded_levels(g.bid_price);ap=padded_levels(g.ask_price);bq=padded_levels(g.bid_qty);aq=padded_levels(g.ask_qty);off=np.maximum(base['off'],0);askoff=off+base['nb'];valid_off=(off<len(levels))&(askoff<len(levels));safeoff=np.minimum(off,max(len(levels)-1,0));safeask=np.minimum(askoff,max(len(levels)-1,0));match=valid_off&np.isclose(bp[:,0],levels[safeoff,0],atol=1e-8,rtol=0)&np.isclose(ap[:,0],levels[safeask,0],atol=1e-8,rtol=0)&np.isclose(bq[:,0],levels[safeoff,1],atol=1e-10,rtol=1e-8)&np.isclose(aq[:,0],levels[safeask,1],atol=1e-10,rtol=1e-8);epoch_break=np.r_[False,base['epoch'][1:]!=base['epoch'][:-1]]
  avail=pd.to_datetime(g.book_available_at,utc=True).astype('int64').to_numpy();stamp=pd.to_datetime(g.book_timestamp,utc=True).astype('int64').to_numpy();age=g.book_age_ns.to_numpy();strict=(avail<cl)&(stamp<cl)&(age>0)&(age<=30*NS);valid=g.book_quality.eq('valid').to_numpy()&quality&match&~epoch_break&strict;d=pd.DataFrame({'t':cl//1000,'gvalid':valid,'mid':(bp[:,0]+ap[:,0])/2,'gspread':ap[:,0]-bp[:,0],'gimb':(bq[:,0]-aq[:,0])/(bq[:,0]+aq[:,0]+1e-10),'gage':age/1e9,'gbook_us':avail//1000});d.to_parquet(target,index=False);stats={'day':a.day,'bars':len(d),'valid':int(valid.sum()),'book_quality':g.book_quality.value_counts().to_dict(),'native_replay':native,'native_invalid':int((~quality).sum()),'cross_replay_mismatch':int((quality&~match).sum()),'epoch_break':int(epoch_break.sum()),'strict_time_failed':int((~strict).sum())};metaout.write_text(json.dumps(stats,indent=2)+'\n');print(json.dumps(stats),flush=True)
if __name__=='__main__':main()
