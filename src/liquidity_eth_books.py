"""Low-priority, resumable top-20 cache for the separate liquidity/ETH study."""
import argparse,json,os
from pathlib import Path
import numpy as np,pandas as pd
from audit import levels
ROOT=Path('runs/liquidity_eth')
def band_depth(p,q,side):
 threshold=p[:,0,None]*(1.0005 if side=='ask' else .9995)
 inside=(p<=threshold) if side=='ask' else (p>=threshold)
 covered=(p[:,-1]>threshold[:,0]) if side=='ask' else (p[:,-1]<threshold[:,0])
 return np.where(inside,p*q,0).sum(axis=1),covered

def walk_bps(p,q,notional,side):
 """Walk a fixed quote notional; partially consume the final level."""
 notional=float(notional);assert notional>0
 cumulative=np.cumsum(p*q,axis=1);prior=cumulative-p*q
 quote=np.maximum(0,np.minimum(p*q,notional-prior));btc=(quote/p).sum(axis=1)
 valid=np.isfinite(p).all(1)&np.isfinite(q).all(1)&(p>0).all(1)&(q>0).all(1)&(cumulative[:,-1]>=notional)&(btc>0)
 average=np.divide(notional,btc,out=np.full(len(p),np.nan),where=valid)
 return np.where(valid,10000*((average/p[:,0]-1) if side=='ask' else (p[:,0]/average-1)),np.nan)

def main():
 p=argparse.ArgumentParser();p.add_argument('--months',default='');p.add_argument('--out',default=str(ROOT));a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
 source=Path('../data/gate/spot/BTC-USDT/monthly');other=Path('../data/okx/spot/BTC-USDT')
 for f in sorted(source.glob('20??-??.parquet')):
  if not '2024-10'<=f.stem<='2026-06' or (a.months and f.stem not in a.months.split(',')):continue
  dest=out/(f.stem+'.npz');of=other/f.name
  if dest.exists():
   with np.load(dest) as z:assert z['t'].size>0 and z['gate_bid_px'].shape[1]==20
   print('reuse',f.stem,flush=True);continue
  if not of.exists():raise FileNotFoundError(of)
  print('phase=book_cache month='+f.stem,flush=True)
  g=pd.read_parquet(f,columns=['bar_close','bid_price','ask_price','bid_qty','ask_qty']);o=pd.read_parquet(of,columns=['bar_close_utc']+[f'{s}_{v}_{i:02d}' for s in ('bid','ask') for v in ('px','qty_btc') for i in range(1,21)])
  gt=pd.to_datetime(g.bar_close,utc=True).astype('int64').to_numpy()//1000;ot=pd.to_datetime(o.bar_close_utc,utc=True).astype('int64').to_numpy()//1000;assert len(np.unique(gt))==len(gt) and len(np.unique(ot))==len(ot)
  common,gi,oi=np.intersect1d(gt,ot,return_indices=True);data={'t':common}
  for side in ('bid','ask'):
   data['gate_'+side+'_px']=levels(g[side+'_price'])[gi];data['gate_'+side+'_qty']=levels(g[side+'_qty'])[gi]
   for field in ('px','qty_btc'):data['okx_'+side+('_px' if field=='px' else '_qty')]=np.column_stack([o[f'{side}_{field}_{i:02d}'].to_numpy() for i in range(1,21)])[oi]
  tmp=dest.with_suffix('.tmp');
  with tmp.open('wb') as fh:np.savez_compressed(fh,**data);fh.flush();os.fsync(fh.fileno())
  tmp.replace(dest);print(json.dumps({'phase':'book_cache_done','month':f.stem,'rows':len(common),'bytes':dest.stat().st_size}),flush=True)
 print('phase=book_cache_complete',flush=True)
if __name__=='__main__':main()
