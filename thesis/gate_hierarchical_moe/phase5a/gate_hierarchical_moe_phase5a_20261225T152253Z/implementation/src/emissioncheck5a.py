"""Guarded independent bounded-grid and original P-transform emission audits."""
import json,sys
from datetime import datetime,timezone
import numpy as np
from preflight5a import sha

def run(root,ctx):
 if ctx.guard() is not True:raise RuntimeError('emission checks require guard')
 base=root.parent;p4b=base/'gate_hierarchical_moe_phase4b_20261225T084552Z';p4a=base/'gate_hierarchical_moe_phase4a_20261224T143203Z';p2=base/'gate_hierarchical_moe_phase2_20261221T095433Z';src=p4b/'phase4b_runner/src'
 receipt=json.loads((root/'receipts/hmm_clock_join.json').read_text());data=root/'data/hmm_emissions.npz'
 if sha(data)!=receipt['output_sha256']:raise ValueError('HMM clock artifact changed')
 with np.load(data,allow_pickle=False) as z:t=z['timestamp'];raw=z['raw']
 cfg=p2/'CONFIG_FROZEN.json';head=p2/'HEAD_FIT_CONFIG.json'
 if sha(cfg)!='dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5' or sha(head)!=json.loads(cfg.read_text())['artifact_sha256']['HEAD_FIT_CONFIG.json']:raise ValueError('Phase 2 transform configuration changed')
 refs=json.loads(head.read_text())['dependencies']['transform_hashes'];transforms={}
 for fold in (1,2,3):
  p=base/f'gate_hierarchical_moe/runs/phase1/fold{fold}_seed42/transforms.json'
  if sha(p)!=refs[f'fold{fold}_seed42']:raise ValueError('transform changed')
  d=json.loads(p.read_text());transforms[fold]=(float(d['mean'][0]),max(float(d['std'][0]),1e-8))
 maxp=0.;design=json.loads((p4a/'DESIGN_FROZEN.json').read_text())
 for year in range(2022,2026):
  for month in range(1,13):
   if ctx.guard() is not True:raise RuntimeError('guard lost')
   label=f'{year:04d}-{month:02d}';p=p4a/'features'/f'{label}.npz'
   if sha(p)!=design['feature_months'][label]:raise ValueError('feature changed '+label)
   with np.load(p,allow_pickle=False) as z:
    ts=z['selected_timestamp'];idx=np.searchsorted(t,ts)
    if np.any(idx>=len(t)) or not np.array_equal(t[idx],ts):raise ValueError('feature join changed '+label)
    for fold,(mean,sd) in transforms.items():
     h=z[f'h_fold{fold}'][:,0];error=float(np.max(np.abs(h-(raw[idx,0]-mean)/sd))) if len(h) else 0.;maxp=max(maxp,error)
     if error>1e-12:raise ValueError('P transform mismatch '+label+' fold '+str(fold))
 sys.path.insert(0,str(src))
 try:
  import context4b
  parent=context4b.Parent(root,ctx.guard);parent.market_modules=None
  sys.path.insert(0,str(parent.src))
  try:
   import grid4a
   if sha(parent.src/'grid4a.py')!=parent.manifest['src/grid4a.py']:raise ValueError('grid reader changed')
   grid=grid4a.Grid()
  finally:sys.path.remove(str(parent.src))
  maximum=[0.,0.];samples=[]
  for year in range(2022,2026):
   for month in (2,5,8,11):
    if ctx.guard() is not True:raise RuntimeError('guard lost')
    point=int(datetime(year,month,15,tzinfo=timezone.utc).timestamp()*1000);i=int(np.searchsorted(t,point))
    if i>=len(t):raise ValueError('missing sampled historical origin')
    at=int(t[i]);prices=grid.read(at-1800000,at+100)[::600]
    if len(prices)!=31 or np.any(~np.isfinite(prices)) or np.any(prices<=0):raise ValueError('invalid sampled price window '+str(at))
    x=np.log(prices);v=max(float(np.std(np.diff(x))),1e-8);independent=np.array([np.log(v),(x[-1]-x[-11])/(np.sqrt(10)*v)]);err=np.abs(independent-raw[i]);maximum=np.maximum(maximum,err)
    if np.any(err>1e-10):raise ValueError('bounded-grid emission mismatch '+str(at)+' '+repr(err.tolist()))
    samples.append(at)
 finally:sys.path.remove(str(src))
 result={'status':'pass_emission_audits','sample_count':len(samples),'sample_timestamps':samples,'max_absolute_error':list(map(float,maximum)),'max_P_transform_error':maxp,'clock_sha256':receipt['output_sha256'],'limitations':'sampled grid comparison, not every eligible row'}
 (root/'receipts/emission_audits.json').write_text(json.dumps(result,sort_keys=True)+'\n');print(json.dumps(result,sort_keys=True),flush=True)
