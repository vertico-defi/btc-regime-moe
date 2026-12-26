"""Integrated real-data Phase 6A pilot, gated by the full design freeze."""
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import design6a,forecast6a,replay6a,runtime6a,store6a,training6a,scope6a
from registry6a import Key,POLICIES
ROOT=Path(__file__).resolve().parents[2];B=scope6a.parent5b(ROOT);DAY=86400000

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def digest(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def run(guard,*,output=None,on_event=lambda event:None):
 if guard() is not True:raise RuntimeError('real resource guard required')
 design=design6a.verify(ROOT);base=ROOT/'pilot' if output is None else Path(output).resolve(strict=True)
 if output is not None and not scope6a.recovery(base/'fits' if (base/'fits').exists() else base/'RECOVERY_ONLY'):raise ValueError('pilot recovery output must be isolated')
 (base/'fits').mkdir(mode=0o700,parents=True,exist_ok=True);(base/'forecasts').mkdir(mode=0o700,parents=True,exist_ok=True)
 prior=base/'INTEGRATED_VERIFIED.json'
 if prior.exists():
  old=json.loads(prior.read_text())
  if old.get('status')!=scope6a.status('pass_real_pilot_all_five_policies') or old.get('design_sha256')!=design or old.get('fit_commit_sha256')!=sha(base/'fits/fold1/COMMIT.json') or old.get('forecast_commit_sha256')!=sha(base/'forecasts/fold1/COMMIT.json') or set(old.get('accounts',{}))!=set(POLICIES):raise ValueError('pilot receipt mismatch')
  for name,expected_digest in old['accounts'].items():
   if sha(base/'accounts'/Key(1,42,name).name/'COMMIT.json')!=expected_digest:raise ValueError('pilot account changed')
  return old
 training6a.fit(1,guard,base/'fits',before_gain_write=lambda:on_event({'state':'gain_write_starting'}));f=forecast6a.generate(1,guard,base/'fits',base/'forecasts',before_write=lambda:on_event({'state':'forecast_write_starting'}));t=f['timestamp'];P=f['probabilities'];parent,Upstream=runtime6a.parent(guard);key=Upstream(1,42,42,'X1','A');pin=parent.pin(key,'forecasts');upstream=parent.evaluation(key);b=upstream.b
 if not np.array_equal(t,upstream.t):raise ValueError('pilot breakout alignment')
 f6folder=B/'forecasts/fold1_e42';fc=json.loads((f6folder/'COMMIT.json').read_text());fb=json.loads((f6folder/'binding.json').read_text())
 if fc['arrays_sha256']!=sha(f6folder/'arrays.npz') or fc['binding_sha256']!=sha(f6folder/'binding.json') or fb['parent_forecast_commit_sha256']!=pin:raise ValueError('pilot parent forecast binding')
 with np.load(f6folder/'arrays.npz',allow_pickle=False) as z:
  if not np.array_equal(t,z['timestamp']) or not np.array_equal(b,z['breakout']):raise ValueError('pilot inherited breakout')
  f6=z['policies'][:,8]
 ap=B/'accounts/fold1_e42_F6_p20';ac=json.loads((ap/'COMMIT.json').read_text())
 if ac['arrays_sha256']!=sha(ap/'arrays.npz') or ac['binding_sha256']!=sha(ap/'binding.json'):raise ValueError('F6 parent account')
 with np.load(ap/'arrays.npz',allow_pickle=False) as z:prior={k:z[k] for k in z.files}
 lo=int(datetime(2023,1,1,tzinfo=timezone.utc).timestamp()*1000);end=int(datetime(2024,1,1,tzinfo=timezone.utc).timestamp()*1000);boundary_path=base/'BOUNDARY.json';boundary=json.loads(boundary_path.read_text()) if boundary_path.exists() else None
 if boundary is not None and (boundary.get('design_sha256')!=design or boundary.get('forecast_commit_sha256')!=sha(base/'forecasts/fold1/COMMIT.json')):raise ValueError('stale pilot boundary')
 days=int(boundary['days']) if boundary else 7
 while days<365:
  if guard() is not True:raise RuntimeError('lost resource guard')
  stop=lo+days*DAY;grid,identity,exact,simulator=runtime6a.bounded_market(parent,lo,stop);outputs={};unresolved=False
  for j,policy in enumerate(POLICIES):
   key=Key(1,42,policy);direction=np.ascontiguousarray(P[:,j]);dependency={'design_sha256':design,'key':key.name,'days':days,'forecast_commit_sha256':sha(base/'forecasts/fold1/COMMIT.json'),'parent_forecast_commit_sha256':pin,'clock_sha256':digest(t),'breakout_sha256':digest(b),'direction_sha256':digest(direction),'grid_identity':list(identity),'lo':lo,'end':stop,'annual_guard_end':end,'scope':'pilot_only'};target=base/'accounts'/key.name;saved=store6a.verify_arrays(target,'phase6a_pilot_account',key.name,dependency)
   if saved is not None:replay6a.validate(key,t,b,direction,grid,exact,saved,pilot_days=days);outputs[policy]=(saved,dependency);continue
   print(json.dumps({'stage':'synthetic_pilot_replay' if scope6a.fixture(ROOT) else 'real_pilot_replay','policy':policy,'days':days,'state':'starting'}),flush=True)
   try:out=replay6a.replay(key,t,b,direction,grid,exact,simulator,pilot_days=days)
   except RuntimeError as e:
    if str(e)!='unresolved_position_or_order':raise
    unresolved=True;break
   if set(out)==set(replay6a.FIELDS)|{'terminal'}:out={k:out[k] for k in replay6a.FIELDS}
   if set(out)!=set(replay6a.FIELDS):raise ValueError('pilot schema')
   outputs[policy]=(out,dependency)
  if unresolved:
   if boundary is not None:raise ValueError('committed pilot boundary no longer safe')
   del grid,outputs;days+=1;continue
  # Independently replay and compare the frozen F6 parent prefix, kept separate.
  try:reference=replay6a.replay(Key(1,42,'G'),t,b,f6,grid,exact,simulator,pilot_days=days)
  except RuntimeError as e:
   if str(e)!='unresolved_position_or_order':raise
   if boundary is not None:raise ValueError('committed reference boundary no longer safe')
   del grid,outputs;days+=1;continue
  replay6a.compare_prefix(prior,reference)
  if boundary is None:boundary={'status':'pass_pilot_boundary','design_sha256':design,'forecast_commit_sha256':sha(base/'forecasts/fold1/COMMIT.json'),'days':days,'scope':'pilot_only'};store6a.put_once(boundary_path,store6a.encode(boundary))
  commits={}
  for policy,(out,dependency) in outputs.items():
   key=Key(1,42,policy);target=base/'accounts'/key.name
   if store6a.verify_arrays(target,'phase6a_pilot_account',key.name,dependency) is None:store6a.commit_arrays(target,'phase6a_pilot_account',key.name,dependency,out,compress=True,before_payload=lambda:on_event({'state':'account_write_starting','policy':policy}))
   saved=store6a.verify_arrays(target,'phase6a_pilot_account',key.name,dependency);replay6a.compare_recovery(out,saved);commits[policy]=sha(target/'COMMIT.json')
  value={'status':scope6a.status('pass_real_pilot_all_five_policies'),'design_sha256':design,'days':days,'accounts':commits,'reference_F6_parent_prefix':'pass','boundary_sha256':sha(boundary_path),'fit_commit_sha256':sha(base/'fits/fold1/COMMIT.json'),'forecast_commit_sha256':sha(base/'forecasts/fold1/COMMIT.json'),'scope':'synthetic_only; not production account evidence' if scope6a.fixture(ROOT) else 'pilot_only; not production account evidence'};store6a.put_once(base/'INTEGRATED_VERIFIED.json',store6a.encode(value));return value
 raise ValueError('no safe common pilot boundary within 2023')
