"""Local cached per-band BTC imbalance and top Gate quotes from verified research bars."""
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd
from audit import levels

def bands(bid,ask):
 return np.column_stack([(bid[:,i:j].sum(1)-ask[:,i:j].sum(1))/(bid[:,i:j].sum(1)+ask[:,i:j].sum(1)+1e-12) for i,j in [(1,5),(5,10),(10,20)]])
def month(gate,okx,out):
 g=pd.read_parquet(gate,columns=['bar_close','bid_price','ask_price','bid_qty','ask_qty']);cols=['bar_close_utc']+[f'{s}_qty_btc_{i:02d}' for s in ('bid','ask') for i in range(1,21)];o=pd.read_parquet(okx,columns=cols)
 gb,ga=levels(g.bid_qty),levels(g.ask_qty);qb,qa=levels(g.bid_price),levels(g.ask_price);gx=bands(gb,ga);ob=np.column_stack([o[f'bid_qty_btc_{i:02d}'].to_numpy() for i in range(1,21)]);oa=np.column_stack([o[f'ask_qty_btc_{i:02d}'].to_numpy() for i in range(1,21)]);ox=bands(ob,oa)
 a=pd.DataFrame({'t':pd.to_datetime(g.bar_close,utc=True).astype('int64').to_numpy()//1000,'gate_bid':qb[:,0],'gate_ask':qa[:,0],'gate_bid_qty':gb[:,0],'gate_ask_qty':ga[:,0],**{f'gate_depth{i}':gx[:,i] for i in range(3)}});b=pd.DataFrame({'t':pd.to_datetime(o.bar_close_utc,utc=True).astype('int64').to_numpy()//1000,**{f'okx_depth{i}':ox[:,i] for i in range(3)}});d=a.merge(b,on='t',how='inner',validate='one_to_one');tmp=out.with_suffix('.tmp');d.to_parquet(tmp,index=False);tmp.replace(out)
def main():
 p=argparse.ArgumentParser();p.add_argument('--root',default='..');p.add_argument('--out',default='runs/historical_depth');a=p.parse_args();root=Path(a.root);out=Path(a.out);out.mkdir(parents=True,exist_ok=True);g=root/'data/gate/spot/BTC-USDT/monthly';o=root/'data/okx/spot/BTC-USDT'
 for f in sorted(g.glob('20??-??.parquet')):
  if not '2024-10'<=f.stem<='2026-06' or not (o/f.name).exists():continue
  dest=out/f.name
  if dest.exists():print('reuse depth',f.stem,flush=True);continue
  print('prepare depth',f.stem,flush=True);month(f,o/f.name,dest);print('depth done',f.stem,flush=True)
 print('depth cache complete',flush=True)
if __name__=='__main__':main()
