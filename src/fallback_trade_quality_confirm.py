"""Reconcile frozen-feature trade bars across November archives and December API."""
import csv,gzip,hashlib,io,json,shutil,subprocess,tempfile,zipfile
from pathlib import Path
import numpy as np,pandas as pd,pyarrow as pa,pyarrow.compute as pc,pyarrow.parquet as pq
ROOT=Path('runs/fallback_confirmation');DT=np.dtype([(k,'<i8') for k in ('id','t','p','q','side')]);NS=10**9;STEP=30*NS

def digest(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 gate=ROOT/'raw/spot/deals/202611/BTC_USDT-202611.csv.gz';gmeta=json.loads(gate.with_name(gate.name+'.json').read_text());assert digest(gate)==gmeta['sha256'];api=json.loads((ROOT/'gate-api-quality.json').read_text());assert api['sequence_gaps']==0 and api['first_sequence_id']==235747659;parts=sorted((ROOT/'raw/gate_api').glob('*.csv.gz'));assert len(parts)==api['window_count'];start=pd.Timestamp('2026-11-19T20:00:00Z').value;end=pd.Timestamp('2026-12-04T00:01:00Z').value;n=(end-start)//STEP;gc=np.zeros(n,dtype='int64');gv=np.zeros(n);gs=np.zeros(n);gbad=np.zeros(n,dtype='int64');print('phase=confirmation_gate_trade_reconciliation',flush=True)
 with tempfile.TemporaryDirectory(dir=ROOT) as td:
  tmp=Path(td);combined=tmp/'gate.csv.gz'
  with gzip.open(combined,'wb',compresslevel=1) as out:
   for path in [gate,*parts]:
    if path!=gate:assert digest(path)==json.loads(path.with_name(path.name+'.json').read_text())['sha256']
    with gzip.open(path,'rb') as f:shutil.copyfileobj(f,out,1024*1024)
  tape_path=tmp/'tape';subprocess.run([str(Path('../studies/gate_archive_opportunities/work/bin/tape').resolve()),str(combined),str(tape_path)],check=True);tape=np.memmap(tape_path,dtype=DT,mode='r');lo,hi=np.searchsorted(tape['t'],[start,end]);tr=tape[lo:hi];b=((tr['t']-start)//STEP).astype('int64');q=tr['q'].astype('float64')/1e12;side=tr['side'];gc+=np.bincount(b,minlength=n);gv+=np.bincount(b,weights=q,minlength=n);gs+=np.bincount(b,weights=q*np.where(side==2,1,-1),minlength=n);gbad+=np.bincount(b,weights=(~np.isin(side,[1,2])|(q<=0)).astype(int),minlength=n).astype('int64');del tr,tape
  sort=Path('../data/gate/spot/BTC-USDT/runtime/trade_sort').resolve();first=int(pd.Timestamp('2026-11-01T00:00:00Z').timestamp());last=int(pd.Timestamp('2026-12-05T00:00:00Z').timestamp());p=subprocess.run([str(sort),str(combined),str(first),str(last),str(start//NS),str(end//NS)],capture_output=True,check=True);gt=pd.read_csv(io.BytesIO(p.stdout),header=None,names=['bar_open_s','open','high','low','close','volume_btc','turnover_usdt','trade_count','trade_quality']);assert len(gt)==n and np.array_equal(gt.bar_open_s.to_numpy(),np.arange(start//NS,end//NS,30));gmatch=(gc==gt.trade_count.to_numpy())&np.isclose(gv,gt.volume_btc.to_numpy(),rtol=1e-8,atol=1e-10)&(gbad==0)&gt.trade_quality.isin(['observed','verified_zero']).to_numpy();gate_audit=p.stderr.decode().splitlines()[-1]
 print('phase=confirmation_okx_trade_reconciliation',flush=True);src=Path('../data/okx/spot/BTC-USDT-trades/monthly/2026-11.parquet');checks=json.loads(Path('../data/okx/spot/BTC-USDT-trades/checks/2026-11.json').read_text());oc=np.zeros(n,dtype='int64');ov=np.zeros(n);os=np.zeros(n);obad=np.zeros(n,dtype='int64');ids=[];overlap_local=[];overlap_zip=[];cut=pd.Timestamp('2026-11-25T00:00:00Z').value;overlap_start=cut-8*3600*NS;all_counts={}
 def aggregate(ns,q,side,tid):
  sel=(ns>=start)&(ns<end);b=((ns[sel]-start)//STEP).astype('int64');qq=q[sel];ss=side[sel];oc[:]+=np.bincount(b,minlength=n);ov[:]+=np.bincount(b,weights=qq,minlength=n);os[:]+=np.bincount(b,weights=qq*np.where(ss=='buy',1,-1),minlength=n);obad[:]+=np.bincount(b,weights=(~np.isin(ss,['buy','sell'])|~np.isfinite(qq)|(qq<=0)).astype(int),minlength=n).astype('int64');ids.append(tid[sel])
 for batch in pq.ParquetFile(src).iter_batches(batch_size=500000,columns=['time_utc','trade_id','side','size_btc','price_usdt']):
  table=pa.Table.from_batches([batch]);ns=pc.cast(table['time_utc'],pa.timestamp('ns',tz='UTC')).combine_chunks().to_numpy().astype('datetime64[ns]').astype('int64');side=table['side'].combine_chunks().to_numpy(zero_copy_only=False);q=pc.cast(table['size_btc'],pa.float64()).combine_chunks().to_numpy(zero_copy_only=False);price=pc.cast(table['price_usdt'],pa.float64()).combine_chunks().to_numpy(zero_copy_only=False);tid=table['trade_id'].combine_chunks().to_numpy();days=pd.to_datetime(ns,unit='ns',utc=True).strftime('%Y-%m-%d');u,c=np.unique(days,return_counts=True)
  for day,count in zip(u,c):all_counts[day]=all_counts.get(day,0)+int(count)
  z=(ns>=overlap_start)&(ns<cut)
  if z.any():overlap_local.append(pd.DataFrame({'id':tid[z],'ns':ns[z],'side':side[z],'q':q[z],'price':price[z]}))
  z=(ns<cut);aggregate(ns[z],q[z],side[z],tid[z])
 for day in pd.date_range('2026-11-25','2026-12-04',freq='D'):
  iso=str(day.date());path=ROOT/'raw/okx_trades'/(iso+'.zip');receipt=json.loads(path.with_name(path.name+'.json').read_text());assert digest(path)==receipt['sha256']
  with zipfile.ZipFile(path) as z:
   files=[x for x in z.namelist() if not x.endswith('/')];assert len(files)==1
   with z.open(files[0]) as f:df=pd.read_csv(f,float_precision='round_trip',usecols=['trade_id','side','price','size','created_time'],dtype={'trade_id':'int64','side':'str','price':'float64','size':'float64','created_time':'int64'})
  ns=df.created_time.to_numpy('int64')*1_000_000;side=df.side.to_numpy();q=df['size'].to_numpy();price=df.price.to_numpy();tid=df.trade_id.to_numpy('int64');z=(ns>=overlap_start)&(ns<cut)
  if z.any():overlap_zip.append(pd.DataFrame({'id':tid[z],'ns':ns[z],'side':side[z],'q':q[z],'price':price[z]}))
  z=ns>=cut;aggregate(ns[z],q[z],side[z],tid[z])
 left=pd.concat(overlap_local).sort_values('id').reset_index(drop=True);right=pd.concat(overlap_zip).sort_values('id').reset_index(drop=True);assert len(left)==len(right) and all(np.array_equal(left[c].to_numpy(),right[c].to_numpy()) for c in ['id','ns','side']) and np.allclose(left.q,right.q,rtol=1e-14,atol=1e-18) and np.allclose(left.price,right.price,rtol=1e-14,atol=1e-10),'OKX normalized monthly vs original ZIP overlap differs';all_ids=np.sort(np.concatenate(ids));gap=np.diff(all_ids);assert (gap==1).all(),f'OKX duplicate or missing trade IDs: {np.unique(gap[gap!=1],return_counts=True)}';dates=pd.to_datetime(np.arange(start,end,STEP),unit='ns',utc=True).strftime('%Y-%m-%d');valid_days={d:bool(d in checks and not checks[d]['gaps'] and all_counts.get(d)==checks[d]['rows']) for d in set(dates) if d<'2026-11-25'};valid_days.update({d:True for d in set(dates) if d>='2026-11-25'});omatch=np.array([valid_days[d] for d in dates])&(obad==0)&((oc==0)|(ov>0));gi=np.divide(gs,gv,out=np.zeros(n),where=gv>0);oi=np.divide(os,ov,out=np.zeros(n),where=ov>0);gi[~gmatch]=np.nan;oi[~omatch]=np.nan;out=pd.DataFrame({'t':(np.arange(start,end,STEP)+STEP)//1000,'gcount':np.log1p(gc),'gvolume':np.log1p(gv),'gate_direction':gi.astype('float32'),'gtrade_valid':gmatch,'ocount':np.log1p(oc),'ovolume':np.log1p(ov),'okx_direction':oi.astype('float32'),'otrade_valid':omatch});out.to_parquet(ROOT/'trades-confirm.parquet',index=False);stats={'bars':n,'gate_valid':int(gmatch.sum()),'okx_valid':int(omatch.sum()),'gate_zero':int((gmatch&(gc==0)).sum()),'okx_zero':int((omatch&(oc==0)).sum()),'gate_count_mismatch':int((gc!=gt.trade_count.to_numpy()).sum()),'okx_monthly_zip_overlap_records':len(left),'okx_overlap_max_quantity_float_difference':float(np.max(np.abs(left.q-right.q))),'okx_sequence_gaps':0,'gate_audit':gate_audit,'gate_api_quality':api,'okx_trade_source_sha256':digest(src)};(ROOT/'trades-confirm-quality.json').write_text(json.dumps(stats,indent=2)+'\n');print(json.dumps(stats),flush=True)
if __name__=='__main__':main()
