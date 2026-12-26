"""Integrated 2025 pilot using the frozen policy and a bounded grid."""
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import scope5c
import bridge5c,freeze5c,numerics5c,parent_audit5c as auth,parent_accounts5c,replay5c,store5c
from registry5c import Key
DAY=86400000
def digest(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def run(root,guard,*,output=None,on_progress=lambda event:None):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('physical resource guard required')
 design=freeze5c.verify(root);base=root/'pilot' if output is None else Path(output).resolve(strict=True)
 if output is not None and (root/'tmp/recovery').resolve() not in base.parents:raise ValueError('recovery pilot must be isolated under tmp/recovery')
 fold=3;seed=42;year=2025;lo=int(datetime(year,1,1,tzinfo=timezone.utc).timestamp()*1000);end=int(datetime(year+1,1,1,tzinfo=timezone.utc).timestamp()*1000)
 if end>numerics5c.STOP:raise ValueError('reserved evaluation boundary')
 p=scope5c.parent(root);folder=p/'forecasts/fold3_e42';_,binding,path=parent_accounts5c.unit(folder,'evaluation_forecast','fold3_e42')
 with np.load(path,allow_pickle=False) as z:t=z['timestamp'];f=z['experts'];b=z['breakout'];old=z['policies'][:,10]
 _,_,wp=parent_accounts5c.unit(p/'models/fold3/K6','allocator','fold3_K6');w=np.asarray(json.loads(wp.read_text())['weights'],dtype=np.float64)
 if not np.array_equal(w,np.array([.8077384700378316,0.,0.,0.,.19226152996216828,0.],dtype=np.float64)):raise ValueError('2025 weights changed')
 probabilities,_=numerics5c.probabilities(f,w,b,old);prior={}
 for policy in ('E1','K6'):
  key=Key(fold,seed,policy);_,_,ap=parent_accounts5c.unit(p/'accounts'/key.name,'annual_account',key.name)
  with np.load(ap,allow_pickle=False) as z:prior[policy]={k:z[k] for k in z.files}
 parent=bridge5c.open_parent(root,guard);boundary_path=base/'BOUNDARY.json';boundary=json.loads(boundary_path.read_text()) if boundary_path.exists() else None
 if boundary is not None and (boundary.get('design_sha256')!=design or boundary.get('forecast_commit_sha256')!=auth.sha(folder/'COMMIT.json')):raise ValueError('pilot boundary identity')
 days=int(boundary['days']) if boundary else 7
 while days<365:
  if guard() is not True:raise RuntimeError('lost resource guard')
  stop=lo+days*DAY;grid,identity,exact,simulator=bridge5c.bounded_market(parent,lo,stop);outputs={};unresolved=False
  for j,policy in enumerate(numerics5c.POLICIES):
   key=Key(fold,seed,policy);dependency={'design_sha256':design,'key':key.name,'days':days,'forecast_commit_sha256':auth.sha(folder/'COMMIT.json'),'weight_payload_sha256':auth.sha(wp),'clock_sha256':digest(t),'breakout_sha256':digest(b),'direction_sha256':digest(probabilities[:,j]),'grid_identity':list(identity),'lo':lo,'end':stop,'annual_guard_end':end,'scope':'pilot_only'}
   target=base/'accounts'/key.name;saved=store5c.verify_arrays(target,'phase5c_pilot_account',key.name,dependency)
   if saved is not None:
    replay5c.validate(key,t,b,probabilities[:,j],grid,exact,saved,pilot_days=days)
    if key.inherited:replay5c.compare_prefix(prior[policy],saved)
    outputs[policy]=(saved,dependency);continue
   on_progress({'state':'replay_starting','policy':policy,'days':days})
   try:out=replay5c.replay(key,t,b,probabilities[:,j],grid,exact,simulator,pilot_days=days,parent=prior.get(policy))
   except RuntimeError as e:
    if str(e)!='unresolved_position_or_order':raise
    unresolved=True;break
   if set(out)==set(replay5c.FIELDS)|{'terminal'}:out={k:out[k] for k in replay5c.FIELDS}
   if set(out)!=set(replay5c.FIELDS) or any(np.asarray(v).dtype.hasobject for v in out.values()):raise ValueError('pilot account schema')
   outputs[policy]=(out,dependency)
  if unresolved:
   if boundary is not None:raise ValueError('committed pilot boundary is no longer safe')
   del grid,outputs;days+=1;continue
  if boundary is None:
   boundary={'status':'pass_pilot_boundary','design_sha256':design,'forecast_commit_sha256':auth.sha(folder/'COMMIT.json'),'days':days,'scope':'pilot_only'};store5c.put_once(boundary_path,store5c.encode(boundary))
  commits={}
  for policy,(out,dependency) in outputs.items():
   key=Key(fold,seed,policy);target=base/'accounts'/key.name
   if store5c.verify_arrays(target,'phase5c_pilot_account',key.name,dependency) is None:store5c.commit_arrays(target,'phase5c_pilot_account',key.name,dependency,out,compress=True)
   saved=store5c.verify_arrays(target,'phase5c_pilot_account',key.name,dependency);replay5c.compare_recovery(out,saved);commits[policy]=auth.sha(target/'COMMIT.json')
  receipt={'status':'pass_integrated_real_pilot','design_sha256':design,'days':days,'accounts':commits,'boundary_sha256':auth.sha(boundary_path),'scope':'pilot_only; not annual evidence'};store5c.put_once(base/'INTEGRATED_VERIFIED.json',store5c.encode(receipt));return receipt
 raise ValueError('no safe common pilot boundary within 2025')
