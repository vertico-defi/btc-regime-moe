"""Verify the complete common input clock against the frozen Phase 2 eligible keys."""
import hashlib,json,os
import numpy as np
from inputs4a import ROOT,EX
from feature_stage4a import MONTHS,STOP,sha,atomic

def run():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('common support verification requires guard')
 source=EX/'gate_hierarchical_moe_phase2_20261221T095433Z/data/development_features.npz'
 if sha(source)!='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff':raise ValueError('Phase 2 eligible input mismatch')
 with np.load(source,allow_pickle=False) as z:old=z['timestamp']
 chunks=[];monthly=[]
 for month in MONTHS:
  path=ROOT/'features'/f'{month}.npz';receipt=json.loads((ROOT/'features'/f'{month}.json').read_text())
  if sha(path)!=receipt['sha256']:raise ValueError('feature artifact mismatch '+month)
  with np.load(path,allow_pickle=False) as z:
   clock=z['timestamp'];eligible=z['eligible'];common=z['common'];selected=z['selected_timestamp']
   if clock.dtype!=np.int64 or eligible.dtype!=bool or common.dtype!=bool or clock.shape!=eligible.shape or common.shape!=clock.shape or np.any(common&~eligible) or not np.array_equal(clock[common],selected):raise ValueError('feature support construction mismatch '+month)
   chunks.append(selected);monthly.append({'month':month,'eligible':int(eligible.sum()),'common':int(common.sum()),'lost_from_original':int((eligible&~common).sum())})
 current=np.concatenate(chunks)
 if old.dtype!=np.int64 or not len(old) or old[-1]>=STOP or np.any(np.diff(old)<=0) or not np.array_equal(current,old):raise ValueError('common support differs from original eligible keys')
 result={'status':'pass','original_rows':len(old),'common_rows':len(current),'lost_from_original':0,'timestamp_sha256':hashlib.sha256(np.ascontiguousarray(current).tobytes()).hexdigest(),'monthly':monthly,'scope':'eligible clock equality only; no E outcomes or new model fits'}
 atomic('common_support_identity.json',result);print(json.dumps({'phase':'common_support','status':'pass','rows':len(current),'lost':0}),flush=True);return result
