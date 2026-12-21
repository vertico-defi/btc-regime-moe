"""Verify historical per-month midpoint byte hashes without reading 2026."""
from pathlib import Path
import hashlib,json
P=Path(__file__).resolve().parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';manifest=json.loads((A/'data/midpoint_hashes.json').read_text());offset=0;rows=[]
with Path(manifest['source']).open('rb') as f:
 for month,meta in manifest['months'].items():
  length=meta['bytes']
  if '2022-06'<=month<='2025-12':
   f.seek(offset);h=hashlib.sha256();left=length
   while left:
    b=f.read(min(4*1024*1024,left));assert b;h.update(b);left-=len(b)
   actual=h.hexdigest();assert actual==meta['sha256'],month;rows.append({'month':month,'bytes':length,'sha256':actual});print('GRID_HASH',month,flush=True)
  offset+=length
out=P/'data';out.mkdir(exist_ok=True);(out/'grid_verification.json').write_text(json.dumps({'status':'pass','monthly_slices':rows,'no_2026_bytes_read':True},indent=2));print('GRID_VERIFIED',len(rows),flush=True)
