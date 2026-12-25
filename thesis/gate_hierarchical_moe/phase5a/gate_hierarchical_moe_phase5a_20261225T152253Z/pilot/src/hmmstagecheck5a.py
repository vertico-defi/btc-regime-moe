"""Synthetic end-to-end fixed-start HMM selection and causal filter test."""
import json,tempfile
from pathlib import Path
import numpy as np
import hmm5a,hmmfit5a,hmmstage5a

def run(root,ctx):
 if ctx.guard() is not True:raise RuntimeError('fixture requires resource guard')
 lib=root/'tmp/hmm_kernel5a_test.so'
 if not lib.is_file():raise ValueError('kernel fixture required')
 with tempfile.TemporaryDirectory(prefix='hmm-stage-fixture-',dir=root/'tmp') as tmp:
  p=Path(tmp);(p/'data').mkdir();(p/'receipts').mkdir();(p/'DESIGN_FROZEN.json').write_text('{"scope":"synthetic-only","status":"frozen_complete","pipeline_integrated":true}\n');design=hmmfit5a.sha(p/'DESIGN_FROZEN.json')
  rng=np.random.default_rng(550);t=1640995200000+np.r_[np.arange(50),np.arange(53,150)].astype(np.int64)*60000;raw=rng.normal(size=(len(t),2));np.savez(p/'data/hmm_emissions.npz',timestamp=t,raw=raw)
  (p/'receipts/hmm_clock_join.json').write_text(json.dumps({'output_sha256':hmmfit5a.sha(p/'data/hmm_emissions.npz')})+'\n')
  result=hmmstage5a.run(p,1,lib,design,ctx.guard);again=hmmstage5a.run(p,1,lib,design,ctx.guard)
  if result!=again:raise AssertionError('selected HMM stage not restartable')
  folder=p/'hmm/fold1';selection=json.loads((folder/'SELECTED.json').read_text())
  if len(selection['attempts'])!=3 or selection['selected_start']!=hmmfit5a.select(selection['attempts'])['start']:raise AssertionError('incorrect HMM selection')
  with np.load(folder/'selected.npz',allow_pickle=False) as x:theta=tuple(x[n].copy() for n in ('pi','P','mu','var'));mean=x['mean'];std=x['std']
  with np.load(folder/'filtered.npz',allow_pickle=False) as x:q=x['q'];s=x['scores'];reset=x['reset'];timestamps=x['timestamp']
  q2,s2,r2=hmm5a.forward(t,(raw-mean)/std,theta,lib);np.testing.assert_array_equal(q,q2);np.testing.assert_array_equal(s,s2);np.testing.assert_array_equal(reset,r2);np.testing.assert_array_equal(timestamps,t)
  summary={'status':'pass_synthetic_selected_hmm_stage','fixed_attempts':3,'selected_start':selection['selected_start'],'rows':len(t),'limitations':'isolated fixture only; no real fit or full scheduler rehearsal'}
  (root/'receipts/hmm_stage_fixture.json').write_text(json.dumps(summary,sort_keys=True)+'\n');print(json.dumps(summary,sort_keys=True),flush=True)
