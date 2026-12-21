import csv,hashlib,json
from pathlib import Path
P=Path(__file__).resolve().parent;root=P.parents[1];r=root/'studies/gate_midpoint_05pct/cache';out=P/'data/source_month_manifest.csv'
with out.open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['month','receipt_path','receipt_sha256','parquet_path','parquet_bytes','valid','expected','duplicates','note'])
 for p in sorted(r.glob('20??-??.json')):
  if p.stem>='2026-01':continue
  d=json.loads(p.read_text());book=root/'orderbooks_100ms_top50'/f'BTCUSDT_spot_orderbook_100ms_top50_{p.stem}.parquet';w.writerow([p.stem,str(p),hashlib.sha256(p.read_bytes()).hexdigest(),str(book),book.stat().st_size if book.exists() else '',d['valid'],d['expected'],d['duplicates'],'receipt is not a content hash of the Parquet or midpoint cache'])
print(out)
