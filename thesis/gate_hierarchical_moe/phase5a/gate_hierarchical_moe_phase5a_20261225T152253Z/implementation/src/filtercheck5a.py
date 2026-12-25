"""Synthetic posterior chunk interruption, restart and corruption checks."""
import json,tempfile
from pathlib import Path
import numpy as np
import hmm5a,hmmfilter5a,hmmfit5a

def run(root,ctx):
 if ctx.guard() is not True:raise RuntimeError('fixture requires resource guard')
 lib=root/'tmp/hmm_kernel5a_test.so'
 if not lib.is_file():raise ValueError('kernel fixture required')
 with tempfile.TemporaryDirectory(prefix='filter-fixture-',dir=root/'tmp') as tmp:
  p=Path(tmp);(p/'DESIGN_FROZEN.json').write_text('{"scope":"synthetic-only"}\n');design=hmmfit5a.sha(p/'DESIGN_FROZEN.json');rng=np.random.default_rng(77)
  t=1640995200000+np.r_[np.arange(31),np.arange(34,90)].astype(np.int64)*60000;z=rng.normal(size=(len(t),2));theta=hmm5a.initial(2);model='0'*64
  class Forced(Exception):pass
  def stop(x):
   if x['chunk']==1:raise Forced()
  try:hmmfilter5a.chunks(p,1,t,z,theta,lib,design,model,ctx.guard,chunk_size=17,event=stop)
  except Forced:pass
  else:raise AssertionError('filter interruption missing')
  info=hmmfilter5a.chunks(p,1,t,z,theta,lib,design,model,ctx.guard,chunk_size=17)
  arrays=[];scores=[];resets=[]
  for rel in info['paths']:
   with np.load(p/rel,allow_pickle=False) as x:arrays.append(x['q']);scores.append(x['scores']);resets.append(x['reset'])
  q,s,r=hmm5a.forward(t,z,theta,lib);np.testing.assert_array_equal(np.concatenate(arrays),q);np.testing.assert_array_equal(np.concatenate(scores),s);np.testing.assert_array_equal(np.concatenate(resets),r)
  first=p/info['paths'][0];first.write_bytes(first.read_bytes()+b'corrupt')
  try:hmmfilter5a.chunks(p,1,t,z,theta,lib,design,model,ctx.guard,chunk_size=17)
  except ValueError:pass
  else:raise AssertionError('corrupt chunk accepted')
  result={'status':'pass_synthetic_filter_recovery','chunks':info['chunks'],'rows':len(t),'corruption_rejected':True,'limitations':'not real data or full connected rehearsal'}
  (root/'receipts/hmm_filter_recovery_fixture.json').write_text(json.dumps(result,sort_keys=True)+'\n');print(json.dumps(result,sort_keys=True),flush=True)
