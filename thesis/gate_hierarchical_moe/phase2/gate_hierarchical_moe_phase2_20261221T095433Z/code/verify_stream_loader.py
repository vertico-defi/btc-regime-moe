"""Validate all frozen stream bindings without replay or outcome access."""
import json
from pathlib import Path
import numpy as np
from phase2_stream_loader import load_stream
P=Path(__file__).resolve().parent.parent
def main():
 rows=[]
 for fold in (1,2,3):
  for seed in (42,43,44):
   x=load_stream(fold,seed,'M');assert np.all(x['direction']==.5);rows.append({'fold':fold,'seed':seed,'rows':len(x['timestamp']),'cutoff':x['cutoff'],'stream_sha256':x['stream_sha256']});print('STREAM_LOADER_VERIFIED',fold,seed,flush=True)
 (P/'review/stream_loader_verification.json').write_text(json.dumps({'status':'pass','records':rows,'E_outcomes_accessed':False,'performance_inspected':False},indent=2)+'\n')
if __name__=='__main__':main()
