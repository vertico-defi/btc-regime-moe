"""Synthetic X1H training, selected checkpoint and interruption recovery."""
import json,random,tempfile
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import torch
import gate_bridge5a,gatefit5a,hmmfit5a
from keys5a import Key

def run(root,ctx):
 if ctx.guard() is not True:raise RuntimeError('fixture requires resource guard')
 with tempfile.TemporaryDirectory(prefix='gate-fit-fixture-',dir=root/'tmp') as tmp:
  base=Path(tmp);a=base/'uninterrupted';b=base/'resumed';a.mkdir();b.mkdir();design=b'{"scope":"synthetic-only"}\n'
  for p in (a,b):(p/'DESIGN_FROZEN.json').write_bytes(design)
  digest=hmmfit5a.sha(a/'DESIGN_FROZEN.json');rng=np.random.default_rng(42);lo=int(datetime(2022,8,1,tzinfo=timezone.utc).timestamp()*1000);hi=int(datetime(2022,11,1,tzinfo=timezone.utc).timestamp()*1000);cut=lo+(hi-lo)*85//100;val=((cut+59999)//60000)*60000
  def mk(t):
   n=len(t);H=np.column_stack((rng.normal(size=(n,13)),rng.dirichlet(np.ones(6),size=n)));z=rng.normal(size=(n,4));y=np.tile(np.array([0.,1.]),n//2)
   return gate_bridge5a.BSlice(t,np.ascontiguousarray(H),np.ascontiguousarray(z),y)
  tr={'B_fit':mk(lo+np.arange(64,dtype=np.int64)*60000),'B_validation':mk(val+np.arange(32,dtype=np.int64)*60000)};key=Key(1,42,42,'X1H','N');up='a'*64
  def seed():torch.manual_seed(7);np.random.seed(7);random.seed(7)
  seed();first=gatefit5a.fit(a,key,tr,digest,up,ctx.guard)
  class Forced(Exception):pass
  def stop(ev):
   if ev['epoch']==2:raise Forced()
  seed()
  try:gatefit5a.fit(b,key,tr,digest,up,ctx.guard,stop)
  except Forced:pass
  else:raise AssertionError('neural interruption missing')
  second=gatefit5a.fit(b,key,tr,digest,up,ctx.guard)
  if first['history']!=second['history'] or first['best_epoch']!=second['best_epoch']:raise AssertionError('gate fit recovery history changed')
  with np.load(a/'models'/key.name/'selected.npz',allow_pickle=False) as x,np.load(b/'models'/key.name/'selected.npz',allow_pickle=False) as y:
   if set(x.files)!=set(y.files) or any(not np.array_equal(x[n],y[n]) for n in x.files):raise AssertionError('gate fit recovery state changed')
  result={'status':'pass_synthetic_gate_recovery','key':key.name,'best_epoch':first['best_epoch'],'final_epoch':first['final_epoch'],'limitations':'isolated synthetic fixture only; not full production rehearsal'}
  (root/'receipts/gate_recovery_fixture.json').write_text(json.dumps(result,sort_keys=True)+'\n');print(json.dumps(result,sort_keys=True),flush=True)
