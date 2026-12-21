"""Freeze protocol and trusted inputs prior to new out-of-sample scoring."""
from pathlib import Path
import json,hashlib,datetime,os
P=Path(__file__).resolve().parent;B=P.parent/'gate_hierarchical_moe'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
files=[P/'PROTOCOL_SOURCE.md',P/'RESUME_PROTOCOL.md',P/'gate_training.py',P/'pilot_pipeline.py',P/'production.py',P/'report_phase1b.py',B/'RUN_MANIFEST.json',B/'split_manifest.json',B/'data/phase0_corrected.csv',B/'data/features.csv']
for fold in (1,2,3):
 for seed in (42,43,44):
  root=B/f'runs/phase1/fold{fold}_seed{seed}';files.extend(root/name for name in ('breakout_best.pt','trend_best.pt','reversion_best.pt','transforms.json'))
hashes={str(x.resolve()):sha(x) for x in files};target=P/'RUN_MANIFEST.json'
if target.exists():
 old=json.loads(target.read_text())
 if old['files']!=hashes:raise RuntimeError('frozen run input/source mismatch; refusing resume')
 print('MANIFEST_REUSED',flush=True)
else:
 x={'run_id':'phase1b_20261219','frozen_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'seeds':[42,43,44],'budgets':[50,300],'epochs_patience':{'50':6,'300':20},'expected_fits':72,'expected_replays':144,'files':hashes};tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps(x,indent=2));os.replace(tmp,target);print('MANIFEST_FROZEN',len(files),flush=True)
