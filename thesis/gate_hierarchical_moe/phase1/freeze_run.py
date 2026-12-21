"""Freeze code/config/input fingerprints before development evaluation."""
from pathlib import Path
import hashlib,json,os,platform,sys,datetime
P=Path(__file__).resolve().parent
files=['SOURCE_PROTOCOL.md','PROTOCOL.md','resolved_config.json','split_manifest.json','aggregation.py','chronology.py','features.py','decimal_midpoint.py','simulator.py','phase1_models.py','integration_training.py','evaluation.py','run_full.py','generate_review.py','report_results.py','data/midpoint_hashes.json','data/phase0_corrected.csv','data/features.csv','data/phase0_precision_resolved.json']
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
obj={'run_id':'phase1_20261218','frozen_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'python':sys.version,'platform':platform.platform(),'seeds':[42,43,44],'device':'cpu','epochs':50,'arms':7,'folds':3,'replays':['raw','calibrated'],'files':{x:sha(P/x) for x in files}}
t=P/'RUN_MANIFEST.json'
if t.exists():
 old=json.loads(t.read_text())
 if old['files']!=obj['files'] or any(old[k]!=obj[k] for k in ('run_id','seeds','device','epochs','arms','folds','replays')):raise RuntimeError('existing frozen manifest differs; refusing resume')
 print('FROZEN_RUN_MANIFEST_REUSED',len(files),flush=True)
else:
 tmp=t.with_suffix('.tmp');tmp.write_text(json.dumps(obj,indent=2));os.replace(tmp,t);print('FROZEN_RUN_MANIFEST',len(files),flush=True)
