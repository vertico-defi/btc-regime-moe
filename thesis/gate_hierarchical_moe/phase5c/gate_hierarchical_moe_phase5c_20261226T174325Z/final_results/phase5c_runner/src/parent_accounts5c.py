"""Verify historical forecast and account commitments without replaying them."""
import json,os,sys
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
import numpy as np
import parent_audit5c as auth,scope5c
P=auth.PARENT;P4=ROOT.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';STOP=1767225600000
def read(p):return json.loads(Path(p).read_text())
def same(a,b):
 return np.array_equal(a,b,equal_nan=True) if a.dtype.kind in 'fc' else np.array_equal(a,b)
def unit(folder,kind,key):
 marker=read(folder/'COMMIT.json');binding=read(folder/'binding.json')
 if marker['kind']!=kind or marker['key']!=key or marker['binding_sha256']!=auth.sha(folder/'binding.json'):raise ValueError('unit identity '+key)
 name='arrays.npz' if 'arrays_sha256' in marker else 'payload.json';field='arrays_sha256' if name=='arrays.npz' else 'payload_sha256'
 if marker[field]!=auth.sha(folder/name):raise ValueError('unit payload '+key)
 parts=folder.resolve().parents;fixtures=auth.ROOT/'tmp/rehearsal';fixture_root=next((x for x in parts if x.parent==fixtures),None)
 expected='synthetic-only' if fixture_root is not None and scope5c.fixture(fixture_root) else auth.EXPECTED['DESIGN_FROZEN.json']
 if binding.get('design_sha256')!=expected:raise ValueError('unit design '+key)
 return marker,binding,folder/name
def main():
 if not auth.guarded():raise RuntimeError('physical resource guard required')
 parent=read(ROOT/'receipts/PARENT_METADATA.json')
 if parent.get('status')!='pass_parent_metadata_authentication' or parent['protocol_sha256']!=auth.sha(ROOT/'PROTOCOL.md'):raise ValueError('parent metadata unverified')
 locked=read(P/'receipts/annual/ALL_VERIFIED.json');records={r['key']:r for r in locked['records']};science=read(P/'SCIENCE_COMPLETE.json');canon_commit=read(P/'numeric/CANONICAL_COMMIT.json')
 if canon_commit['canonical_sha256']!=auth.sha(P/'numeric/canonical.npz'):raise ValueError('canonical identity')
 with np.load(P/'numeric/canonical.npz',allow_pickle=False) as z:daily=z['daily'].copy();ext=z['extrema'].copy();selected=z['selected'].copy()
 if daily.shape!=(1096,3,14) or ext.shape!=(3,3,14,5) or selected.shape!=(3,) or not np.array_equal(selected,np.zeros(3,dtype=selected.dtype)):raise ValueError('canonical axes or preselection')
 expected_weights=([1.,0.,0.,0.,0.,0.],[1.,0.,0.,0.,0.,0.],[.8077384700378316,0.,0.,0.,.19226152996216828,0.]);lengths=(516535,506530,522725);bounds=(0,365,731,1096);summary=[]
 for fold in (1,2,3):
  alloc=P/'models'/f'fold{fold}'/'K6';m,_,payload=unit(alloc,'allocator',f'fold{fold}_K6');weights=np.asarray(read(payload)['weights'],dtype=np.float64)
  if not np.array_equal(weights,np.asarray(expected_weights[fold-1],dtype=np.float64)):raise ValueError('frozen weight mismatch')
  selection=P/'models'/f'fold{fold}'/'S';_,_,sp=unit(selection,'single_selection',f'fold{fold}_S')
  if read(sp)['single_expert']!=1:raise ValueError('preselected expert mismatch')
  lo=int(datetime(2022+fold,1,1,tzinfo=timezone.utc).timestamp()*1000);end=int(datetime(2023+fold,1,1,tzinfo=timezone.utc).timestamp()*1000)
  if end>STOP:raise ValueError('reserved period')
  for seed in (42,43,44):
   if not auth.guarded():raise RuntimeError('lost physical resource guard')
   key=f'fold{fold}_e{seed}';folder=P/'forecasts'/key;marker,binding,path=unit(folder,'evaluation_forecast',key)
   stage=read(P/'receipts/stages/forecast'/f'fold{fold}'/f'e{seed}.json')
   for name in ('COMMIT.json','binding.json','arrays.npz'):
    rel=f'forecasts/{key}/{name}'
    if stage['artifacts'][rel]['sha256']!=auth.sha(folder/name):raise ValueError('forecast stage mismatch')
   if binding.get('E_outcomes_accessed') is not False or binding['allocation_sha256'][1]!=m['payload_sha256']:raise ValueError('forecast dependency mismatch')
   with np.load(path,allow_pickle=False) as z:
    t=z['timestamp'];f=z['experts'];pol=z['policies'];b=z['breakout'];chosen=z['selected']
    if t.dtype!=np.int64 or t.shape!=(lengths[fold-1],) or np.any(np.diff(t)<=0) or np.any((t<lo)|(t>=end)) or np.any(t%60000):raise ValueError('historical clock mismatch')
    if f.shape!=(len(t),6) or pol.shape[0]!=len(t) or pol.shape[1]<11 or b.shape!=t.shape or chosen.shape!=t.shape or any(x.dtype!=np.float64 or not np.isfinite(x).all() for x in (f,pol,b,chosen)):raise ValueError('forecast arrays invalid')
    k=np.sum(f*weights,axis=1);k[np.all(f==.5,axis=1)]=.5
    if not np.array_equal(k,pol[:,10]) or not np.array_equal(f[:,0],pol[:,0]) or not np.array_equal(chosen,f[:,0]):raise ValueError('parent E1/K6/S forecast identity')
    if fold<3 and not np.array_equal(k,f[:,0]):raise ValueError('zero-weight year forecast mismatch')
    old=P4/'forecasts'/f'fold{fold}_seed{seed}';om=read(old/'COMMIT.json')
    if auth.sha(old/'COMMIT.json')!=binding['parent_forecast_commit_sha256'] or auth.sha(old/'E.npz')!=om['E_sha256']:raise ValueError('upstream forecast identity')
    with np.load(old/'E.npz',allow_pickle=False) as z4:
     if not np.array_equal(z4['timestamp'],t) or not np.array_equal(z4['B'],b):raise ValueError('upstream breakout or clock mismatch')
    account_data=[]
    for policy,index in (('E1',0),('K6',10)):
     name=f'{key}_{policy}_p20';af=P/'accounts'/name;am,ab,ap=unit(af,'annual_account',name);rec=records[name]
     if rec['account_commit_sha256']!=auth.sha(af/'COMMIT.json') or rec['account_sha256']!=auth.sha(ap) or rec['forecast_commit_sha256']!=auth.sha(folder/'COMMIT.json') or ab['forecast_commit_sha256']!=auth.sha(folder/'COMMIT.json'):raise ValueError('account lineage mismatch')
     with np.load(ap,allow_pickle=False) as a:
      dd=a['daily'];ee=a['extrema'];raw=a['calls'];target=np.where((t+600200<end)&(b>=.2)&(pol[:,index]>=.55),1,np.where((t+600200<end)&(b>=.2)&(pol[:,index]<=.45),-1,0)).astype(np.int8)
      if not np.array_equal(raw,target) or not np.array_equal(dd,daily[bounds[fold-1]:bounds[fold],seed-42,index]) or not np.array_equal(ee,ext[fold-1,seed-42,index]) or abs(float(np.prod(1+dd))-float(ee[2]))>2e-10:raise ValueError('account call or canonical reconciliation')
      account_data.append({x:a[x].copy() for x in a.files})
    if fold<3 and (set(account_data[0])!=set(account_data[1]) or any(not same(account_data[0][q],account_data[1][q]) for q in account_data[0])):raise ValueError('zero-weight year account mismatch')
    summary.append({'fold':fold,'seed':seed,'clock_rows':len(t),'forecast_commit_sha256':auth.sha(folder/'COMMIT.json'),'E1_account_sha256':records[f'{key}_E1_p20']['account_sha256'],'K6_account_sha256':records[f'{key}_K6_p20']['account_sha256']})
   print(json.dumps({'fold':fold,'seed':seed,'state':'forecast_and_account_commitments_verified'}),flush=True)
 result={'status':'pass_parent_forecast_and_account_commitments','cells':summary,'accounts':18,'daily_rows':6576,'limits':'Independent trace and fill validation against the bounded price grid and the complete 5C pipeline remain required.'}
 p=ROOT/'receipts/PARENT_ACCOUNTS.json';fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(result,sort_keys=True),flush=True)
if __name__=='__main__':main()
