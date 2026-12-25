"""Synthetic EM checkpoint/interruption test; never writes production model state."""
import json,tempfile
from pathlib import Path
import numpy as np
import hmmfit5a

def run(root,ctx):
 if ctx.guard() is not True:raise RuntimeError('fixture requires resource guard')
 lib=root/'tmp/hmm_kernel5a_test.so'
 if not lib.is_file():raise ValueError('run guarded kernel fixture first')
 with tempfile.TemporaryDirectory(prefix='hmm-recovery-fixture-',dir=root/'tmp') as tmp:
  base=Path(tmp);a=base/'uninterrupted';b=base/'resumed';a.mkdir();b.mkdir();design=b'{"scope":"synthetic-only"}\n'
  for p in (a,b):(p/'DESIGN_FROZEN.json').write_bytes(design)
  digest=hmmfit5a.sha(a/'DESIGN_FROZEN.json');rng=np.random.default_rng(42);t=1640995200000+np.r_[np.arange(23),np.arange(26,80)].astype(np.int64)*60000;z=rng.normal(size=(len(t),2))
  first,theta=hmmfit5a.fit_start(a,1,0,t,z,lib,digest,ctx.guard)
  class ForcedInterruption(Exception):pass
  def stop(ev):
   if ev['iteration']==2:raise ForcedInterruption()
  try:hmmfit5a.fit_start(b,1,0,t,z,lib,digest,ctx.guard,stop)
  except ForcedInterruption:pass
  else:raise AssertionError('interruption not exercised')
  second,other=hmmfit5a.fit_start(b,1,0,t,z,lib,digest,ctx.guard)
  if first!=second:raise AssertionError('EM recovery metadata differs')
  for x,y in zip(theta,other):np.testing.assert_array_equal(x,y)
  item=b/'hmm/fold1/start0/iteration_001.npz';data=item.read_bytes();item.write_bytes(data+b'changed')
  try:hmmfit5a.fit_start(b,1,0,t,z,lib,digest,ctx.guard)
  except ValueError:pass
  else:raise AssertionError('corrupt iteration accepted')
  result={'status':'pass_synthetic_em_recovery','iterations':first['iterations'],'convergence':first['status'],'corruption_rejected':True,'limitations':'not real data or complete pipeline rehearsal'}
  (root/'receipts/hmm_em_recovery_fixture.json').write_text(json.dumps(result,sort_keys=True)+'\n');print(json.dumps(result,sort_keys=True),flush=True)
