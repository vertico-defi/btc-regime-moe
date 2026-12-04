"""Inventory published monthly research grids, not a raw-feed certification."""
import argparse, json, re
from pathlib import Path
import pyarrow.parquet as pq

def main():
 p=argparse.ArgumentParser(); p.add_argument('--root',default='..'); a=p.parse_args(); root=Path(a.root)/'data'; result={}
 for venue,pattern in [('gate_books','gate/spot/BTC-USDT/monthly/*.parquet'),('gate_trade_bars','gate/spot/BTC-USDT/trade_bars/*.parquet'),('okx_books','okx/spot/BTC-USDT/*.parquet'),('okx_trade_archives','okx/spot/BTC-USDT-trades/monthly/*')]:
  files=sorted(root.glob(pattern)); result[venue]=[{'name':f.name,'bytes':f.stat().st_size,**({'rows':pq.ParquetFile(f).metadata.num_rows} if f.suffix=='.parquet' else {})} for f in files if f.is_file()]
 gate={x['name'] for x in result['gate_books']}; okx={x['name'] for x in result['okx_books']}; common=sorted(x for x in gate & okx if re.fullmatch(r'20\d\d-\d\d\.parquet',x)); result['common_months']=common; result['common_2024_10_through_2026_07']=[x for x in common if '2024-10'<=x[:7]<='2026-07']
 print(json.dumps(result,indent=2))
if __name__=='__main__': main()
