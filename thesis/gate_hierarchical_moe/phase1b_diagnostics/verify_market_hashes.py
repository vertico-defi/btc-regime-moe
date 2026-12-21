"""Verify historical grid slice hashes and fingerprint source Parquets."""
from pathlib import Path
import hashlib,json,time
P=Path(__file__).resolve().parent;A=P.parent/'gate_hierarchical_moe';root=P.parents[1];m=json.loads((A/'RUN_MANIFEST.json').read_text());hmap=json.loads((A/'data/midpoint_hashes.json').read_text())
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b);time.sleep(.01)
 return h.hexdigest()
code={}
for name in ('decimal_midpoint.py','simulator.py','data/midpoint_hashes.json'):
 actual=sha(A/name);assert actual==m['files'][name];code[name]=actual
chosen=('2023-11','2024-01','2024-08');offset=0;grid={}
with Path(hmap['source']).open('rb') as f:
 for month,meta in hmap['months'].items():
  length=meta['bytes']
  if month in chosen:
   f.seek(offset);h=hashlib.sha256();remaining=length
   while remaining:
    b=f.read(min(4*1024*1024,remaining));assert b;h.update(b);remaining-=len(b)
   actual=h.hexdigest();assert actual==meta['sha256'];grid[month]=actual;print('GRID_HASH_PASS',month,flush=True)
  offset+=length
raw={}
for month in chosen:
 p=root/'orderbooks_100ms_top50'/f'BTCUSDT_spot_orderbook_100ms_top50_{month}.parquet';raw[month]={'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p),'comparison':'newly computed fingerprint; no previous full Parquet hash available'};print('PARQUET_HASHED',month,flush=True)
(P/'results/market_hashes.json').write_text(json.dumps({'phase1_code_hashes_verified':code,'grid_months_match_frozen_hashes':grid,'source_parquet_fingerprints':raw},indent=2));print('MARKET_HASHES_COMPLETE',flush=True)
