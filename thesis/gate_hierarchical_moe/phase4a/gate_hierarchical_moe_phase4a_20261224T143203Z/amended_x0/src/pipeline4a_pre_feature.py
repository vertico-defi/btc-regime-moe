"""Guarded Phase 4A preflight. Production pipeline is not yet implemented."""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
from inputs4a import ROOT,EX

def atomic(name,obj):
 p=ROOT/name; q=p.with_suffix(p.suffix+'.tmp')
 with q.open('w') as f:
  json.dump(obj,f,sort_keys=True,indent=2); f.write('\n'); f.flush(); os.fsync(f.fileno())
 os.replace(q,p)

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  while True:
   data=f.read(4*1024*1024)
   if not data: break
   h.update(data)
 return h.hexdigest()

def run():
 os.umask(0o077)
 if not os.environ.get('PHASE4A_GUARD_PID'): raise RuntimeError('preflight must run under resource guard')
 start=time.monotonic(); tests=subprocess.run([sys.executable,'-B','-m','unittest','discover','-s','src','-p','test_*.py','-v'],capture_output=True,text=True)
 (ROOT/'logs'/'preflight_tests.log').write_text(tests.stdout+tests.stderr)
 if tests.returncode: raise RuntimeError('feature tests failed')
 anchors={
 'gate_hierarchical_moe/split_manifest.json':'cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f',
 'gate_hierarchical_moe_phase2_20261221T095433Z/CONFIG_FROZEN.json':'dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5',
 'gate_hierarchical_moe_phase2_20261221T095433Z/data/development_features.npz':'a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff',
 'gate_hierarchical_moe_phase2_20261221T095433Z/data/training_labels.npz':'4da678aa0bc328e841332ca6979ed0a106ef953bb51441e137d66c6e0f65fcd9',
 'gate_hierarchical_moe_phase3a_20261221T222741Z/phase3a_four_expert_review_small.zip':'054f84ff02bda6ecf940f793ae46f9e08f74fa67822bfda4687b6242672cba2c',
 'gate_hierarchical_moe_phase3a_20261221T222741Z/DESIGN_FROZEN.json':'00149c3db5fbbddd4aca0fa54b24ff975a4e561eb5dc74ebb5d0b92c969698a9',
 'gate_hierarchical_moe_phase3a_20261221T222741Z/CONFIG_FROZEN.json':'c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8',
 'gate_hierarchical_moe_phase3c_20261223T181655Z/phase3c_diagnostics_review_small.zip':'9f5aa9d195c698f1a672f71b8df71893946d40b602450b6ddb2bf402eb051eae',
 'gate_hierarchical_moe_phase3d_20261224T081945Z/phase3d_entry_value_review_small.zip':'356cd87c768275a201edf5ed2ba85c9ce19c64b2f5b2d0d7da273ceba883b260'}
 verified={}
 for name,want in anchors.items():
  path=EX/name; got=sha(path)
  if got!=want: raise RuntimeError(f'anchor mismatch {name}: {got} != {want}')
  verified[name]=got
 atomic('preflight_anchors.json',{'status':'pass','anchors':verified})
 import pyarrow.parquet as pq
 months=[]
 for y in range(2021,2026):
  for m in (range(12,13) if y==2021 else range(1,13)):
   month=f'{y}-{m:02d}'
   source=EX.parent/'orderbooks_100ms_top50'/f'BTCUSDT_spot_orderbook_100ms_top50_{month}.parquet'
   pf=pq.ParquetFile(source)
   schema=pf.schema_arrow
   required={'exchange','grid_ts_utc','last_book_ts_utc','book_status','bids','asks'}
   if not required.issubset(schema.names): raise RuntimeError(f'missing columns for {month}')
   if str(schema.field('grid_ts_utc').type)!='timestamp[ms, tz=UTC]' or str(schema.field('last_book_ts_utc').type)!='timestamp[ns, tz=UTC]': raise RuntimeError(f'unexpected timestamp units for {month}')
   if (schema.metadata or {}).get(b'instrument') != b'BTC/USDT spot': raise RuntimeError(f'instrument mismatch for {month}')
   months.append({'month':month,'file_size':source.stat().st_size,'row_groups':pf.num_row_groups,'rows':pf.metadata.num_rows,'schema_sha256':hashlib.sha256(str(schema).encode()).hexdigest()})
   atomic('preflight_source_schema.json',{'status':'in_progress','months':months,'boundary_note':'metadata only; no market rows read'})
 atomic('preflight_source_schema.json',{'status':'pass_metadata_only','months':months,'boundary_note':'metadata only; no market rows read; row-level L1 provenance and midpoint parity remain unverified'})
 from l1_extract4a_v2 import run as l1_extract, valid_source_path
 from audit4a import audit_invalid
 pilot=l1_extract()
 code_hash=sha(ROOT/'phase4a_runner/src/l1_extract4a_v2.py')
 old_hash='78cb7a3a241d3b5d7aa3143ed95a41d37676ea2595317ac7b962fa91b1ddc2de'
 months=['2021-12']+[f'{y}-{m:02}' for y in range(2022,2026) for m in range(1,13)]
 completed=[]; total_valid=0; total_matches=0; elapsed=[]
 for month in months:
  receipt=ROOT/'l1_projection'/f'{month}.receipt.json'; projection=ROOT/'l1_projection'/f'{month}.json'
  if receipt.exists():
   d=json.loads(receipt.read_text())
   if d.get('status')!='pass_month' or sha(projection)!=d['projection_sha256'] or list(valid_source_path(month)[1])!=d['source_identity'] or d.get('extractor_sha256') not in (code_hash,old_hash):
    raise ValueError(f'unsafe stale extraction receipt {month}')
  else:
   atomic('phase4a_status.json',{'phase':'l1_extraction','current_month':month,'months_completed':len(completed),'months_total':49,'valid_observations':total_valid,'midpoint_matches':total_matches,'last_month_seconds':elapsed[-1] if elapsed else None,'estimated_remaining_s':round(sum(elapsed)/len(elapsed)*(49-len(completed))) if elapsed else None})
   d=l1_extract(month,pilot=False)
   d['extractor_sha256']=code_hash
   atomic(f'l1_projection/{month}.receipt.json',d)
  audit=audit_invalid(month)
  atomic(f'l1_projection/{month}.audit.json',audit)
  completed.append(month);total_valid+=d['counts']['valid'];total_matches+=d['counts']['midpoint_equal'];elapsed.append(d['elapsed_s'])
  row={'phase':'l1_extraction','current_month':month,'months_completed':len(completed),'months_total':49,'valid_observations':total_valid,'midpoint_matches':total_matches,'last_month_seconds':d['elapsed_s'],'estimated_remaining_s':round(sum(elapsed)/len(elapsed)*(49-len(completed)))}
  atomic('phase4a_status.json',row);print(json.dumps(row),flush=True)
 atomic('phase4a_status.json',{'phase':'implementation_incomplete','seconds':round(time.monotonic()-start,2),'anchors_verified':len(verified),'synthetic_tests':3,'message':'Monthly L1 extraction complete; training, replay and downstream pipeline remain unimplemented.'})
 print('Preflight only: production explicitly blocked because the complete pipeline has not been implemented.',flush=True)
 return 0
if __name__=='__main__':
 if len(sys.argv)!=2 or sys.argv[1]!='run': raise SystemExit('Only guarded preflight is implemented; no production, report, archive or publication task is available.')
 raise SystemExit(run())
