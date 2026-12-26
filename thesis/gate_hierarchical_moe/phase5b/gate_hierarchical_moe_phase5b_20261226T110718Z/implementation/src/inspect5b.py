"""Read-only inspection of committed Phase 5B historical decisions."""
import argparse,json,sys
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import annual_lock5b,fit_stage5b,models5b,parent5b,rank_stage5b,store5b,streams5b
from registry5b import Key
ROOT=Path(__file__).resolve().parents[2]

def parse(argv):
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--fold',type=int,choices=(1,2,3),required=True);p.add_argument('--bank-seed',type=int,choices=(42,43,44),required=True);p.add_argument('--policy',choices=models5b.POLICIES+('S',),required=True);p.add_argument('--event',choices=('entry','abstention','blocked','all'),default='all');p.add_argument('--last',type=int,default=10);p.add_argument('--timestamp');p.add_argument('--scope',choices=('annual','pilot'),default='annual');a=p.parse_args(argv)
 if not 1<=a.last<=100:raise ValueError('--last must be between 1 and 100')
 if a.scope=='pilot' and (a.fold,a.bank_seed)!=(1,42):raise ValueError('pilot scope is fold 1, seed 42')
 a.timestamp_ms=None
 if a.timestamp:
  dt=datetime.fromisoformat(a.timestamp.replace('Z','+00:00'))
  if dt.tzinfo is None or dt.utcoffset()!=timezone.utc.utcoffset(dt):raise ValueError('timestamp must explicitly specify UTC')
  ts=int(dt.timestamp()*1000)
  if ts>=1767225600000:raise ValueError('reserved 2026 timestamp is forbidden')
  if dt.year!=2022+a.fold or ts%60000 or dt.microsecond:raise ValueError('timestamp is not a UTC minute in the selected evaluation fold')
  a.timestamp_ms=ts
 return a
def _read(p):
 p=Path(p).absolute()
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing inspection input')
 return json.loads(p.read_text())
def _unit(folder,kind,key,design):
 binding=_read(folder/'binding.json')
 if binding.get('design_sha256')!=design:raise ValueError('unit design mismatch')
 value=store5b.verify(folder,kind,key,binding)
 if value is None:raise ValueError('uncommitted inspection unit')
 return value
def _sources(root,guard,fold,seed,design):
 parent,key_factory=parent5b.open_parent(root,guard);pk=key_factory(fold,seed,seed,'X1','A');parent_sha=parent.pin(pk,'forecasts');E=parent.evaluation(pk);name=f'fold{fold}_e{seed}';folder=root/'forecasts'/name;binding=_read(folder/'binding.json');stream=store5b.verify_arrays(folder,'evaluation_forecast',name,binding)
 if stream is None or binding.get('design_sha256')!=design or binding.get('fold')!=fold or binding.get('seed')!=seed or binding.get('parent_forecast_commit_sha256')!=parent_sha or binding.get('E_outcomes_accessed') is not False:raise ValueError('unverified inspection forecast')
 base=root/'models'/f'fold{fold}';heads=[_unit(base/f'E{j}','expert',f'fold{fold}_E{j}',design) for j in range(1,7)];allocs={v:_unit(base/v,'allocator',f'fold{fold}_{v}',design) for v in ('K4','K6')};selected=_unit(base/'S','single_selection',f'fold{fold}_S',design)['single_expert'];cals=[_unit(base/'calibration'/p,'scoring_calibration',f'fold{fold}_{p}',design) for p in models5b.POLICIES[:12]]
 if binding['expert_sha256']!=[fit_stage5b.digest(x) for x in heads] or binding['allocation_sha256']!=[fit_stage5b.digest(allocs[x]) for x in ('K4','K6')] or binding['selection']!=selected or binding['calibration_sha256']!=[fit_stage5b.digest(x) for x in cals]:raise ValueError('forecast dependency mismatch')
 t,S,source=streams5b.evaluation_signals(root,fold,guard);expected=streams5b.evaluation_forecast(t,S,E.t,E.b,heads,{'allocators':allocs,'single_expert':selected})
 if binding.get('evaluation_signal_inputs')!=source or set(expected)!=set(stream) or any(not np.array_equal(expected[k],stream[k]) for k in expected):raise ValueError('inspection forecast reconstruction')
 import receipt5b
 if receipt5b._scope(root)=='synthetic':
  bank1,bank3=parent.legacy_banks(fold,seed);return stream,heads,allocs,selected,{'OP':np.sum(bank1*.25,axis=1),'OL':np.sum(bank3*.25,axis=1)},{'OP':bank1,'OL':bank3}
 old=root.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z'/'forecasts'/f'fold{fold}_seed{seed}';m=_read(old/'COMMIT.json');audit=_read(root/'receipts/legacy'/f'fold{fold}_e{seed}_OP_p20.json')
 if fit_stage5b.bytes_sha(old/'COMMIT.json')!=audit['forecast_commit_sha256'] or fit_stage5b.bytes_sha(old/'E.npz')!=m['E_sha256']:raise ValueError('legacy forecast identity')
 with np.load(old/'E.npz',allow_pickle=False) as z:
  op=z['p_X1_F'].copy();ol=z['p_X3_F'].copy();bank1=z['P_B1'].copy();bank3=z['P_B3'].copy()
  if not np.array_equal(z['timestamp'],t) or not np.array_equal(z['B'],E.b) or not np.array_equal(np.sum(bank1*.25,axis=1),op) or not np.array_equal(np.sum(bank3*.25,axis=1),ol):raise ValueError('legacy inspection parity')
 return stream,heads,allocs,selected,{'OP':op,'OL':ol},{'OP':bank1,'OL':bank3}
def _account(root,key,scope,design,guard):
 if scope=='annual':
  annual_lock5b.verify(root,design,guard)
  if key.inherited:
   import receipt5b
   if receipt5b._scope(root)=='synthetic':
    parent,_=parent5b.open_parent(root,guard);return parent.account(key)
   p=root.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z'/'cells'/f'fold{key.fold}_seed{key.seed}'/'accounts'/('X1_F_p20' if key.policy=='OP' else 'X3_F_p20')/'account.npz'
   with np.load(p,allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}
  folder=root/'accounts'/key.name;kind='annual_account'
 else:
  marker=_read(root/'pilot/PREFIX_VERIFIED.json')
  if marker.get('status')!='pass_pilot_prefixes' or marker.get('design_sha256')!=design or marker.get('policy_count')!=14:raise ValueError('pilot prefixes not yet verified')
  folder=root/'pilot/accounts'/key.name;kind='pilot_account'
  if marker.get('account_commit_sha256',{}).get(key.name)!=fit_stage5b.bytes_sha(folder/'COMMIT.json'):raise ValueError('pilot account identity')
 binding=_read(folder/'binding.json');account=store5b.verify_arrays(folder,kind,key.name,binding)
 if account is None or binding.get('design_sha256')!=design:raise ValueError('unverified inspection account')
 return account
def _features(root,fold,ms):
 dt=datetime.fromtimestamp(ms/1000,timezone.utc);month=dt.strftime('%Y-%m');p=root.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';design=p/'DESIGN_FROZEN.json'
 import receipt5b
 if receipt5b._scope(root)=='synthetic':
  with np.load(root/'synthetic_parent/features'/f'{month}.npz',allow_pickle=False) as z:
   t=z['timestamp'];idx=int(np.searchsorted(t,ms))
   if idx>=len(t) or int(t[idx])!=ms:raise ValueError('synthetic feature timestamp missing')
   return z['X'][idx].copy(),z['U'][idx].copy(),z['L'][idx].copy()
 if fit_stage5b.bytes_sha(design)!='4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37':raise ValueError('parent feature design')
 expected=_read(design)['feature_months'][month];source=p/'features'/f'{month}.npz'
 if fit_stage5b.bytes_sha(source)!=expected:raise ValueError('parent feature identity')
 with np.load(source,allow_pickle=False) as z:
  t=z['selected_timestamp'];idx=int(np.searchsorted(t,ms))
  if idx>=len(t) or int(t[idx])!=ms:raise ValueError('feature timestamp missing')
  X=z[f'X_fold{fold}'][idx].copy();U=z['U'][idx].copy();L=z['L'][idx].copy()
 return X,U,L
def _weights(policy,signal,allocs,selected):
 if policy=='S':policy=f'E{selected}'
 if policy.startswith('E') and len(policy)==2:
  w=np.zeros(6);w[int(policy[1])-1]=1;return w.tolist(),0.
 if policy=='F4':return [.25]*4+[0.,0.],0.
 if policy=='Z6':return [1/6]*4+[0.,0.],2/6
 if policy=='F6':return [1/6]*6,0.
 if policy=='K4':return list(allocs['K4']['weights'])+[0.,0.],0.
 if policy=='K6':return list(allocs['K6']['weights']),0.
 if policy=='ACT6':
  active=signal!=0;n=int(active.sum());return (active.astype(float)/n if n else np.zeros(6)).tolist(),(0. if n else 1.)
 return [.25]*4,0.
def main(argv=None):
 a=parse(sys.argv[1:] if argv is None else argv)
 from context5b import Context
 ctx=Context();fits=fit_stage5b.FitStages(ROOT,ctx.guard);fits._verify_design();design=fits.design_sha;stream,heads,allocs,selected,legacy,legacy_experts=_sources(ROOT,ctx.guard,a.fold,a.bank_seed,design);policy=f'E{selected}' if a.policy=='S' else a.policy;key=Key(a.fold,a.bank_seed,policy);account=_account(ROOT,key,a.scope,design,ctx.guard);t=stream['timestamp'];n=len(account['calls']);t=t[:n]
 if n>len(stream['timestamp']) or any(np.asarray(account[k]).shape!=(n,) for k in ('calls','available','orders','position','pending','scheduled')):raise ValueError('inspection account clock')
 tr=account['trades'];trade_by_index={int(row['index']):(j,row) for j,row in enumerate(tr)};mask=np.ones(n,bool)
 if a.event=='entry':mask[:]=False;mask[tr['index']]=True
 elif a.event=='abstention':mask=account['scheduled']&(account['calls']==0)
 elif a.event=='blocked':mask=(account['calls']!=0)&~account['available']
 if a.timestamp_ms is not None:
  i=int(np.searchsorted(t,a.timestamp_ms))
  if i>=n or int(t[i])!=a.timestamp_ms:raise ValueError('timestamp is not on the authenticated account clock')
  indices=[i] if mask[i] else []
 else:indices=np.flatnonzero(mask)[-a.last:].tolist()
 import receipt5b
 if receipt5b._scope(ROOT)=='synthetic':
  parent,_=parent5b.open_parent(ROOT,ctx.guard);qt,q,_=parent.posterior(a.fold)
 else:qt,q,_=rank_stage5b.posterior(ROOT,a.fold)
 rows=[]
 for i in indices:
  ms=int(t[i]);X,U,L=_features(ROOT,a.fold,ms);signal=stream['signals'][i];reconstructed=models5b.signals(X[None,:],U[None,:],L[None,:])[0]
  if not np.array_equal(signal,reconstructed):raise ValueError('inspection feature/signal mismatch')
  qi=int(np.searchsorted(qt,ms))
  if qi>=len(qt) or int(qt[qi])!=ms:raise ValueError('inspection posterior missing')
  probabilities=stream['experts'][i];P=stream['policies'][i];b=float(stream['breakout'][i]);p=float(legacy[policy][i]) if policy in legacy else float(P[models5b.POLICIES.index(policy)]);weights,neutral=_weights(a.policy,signal,allocs,selected);found=trade_by_index.get(i);trade=None
  if found is not None:
   j,row=found;trade={'entry_utc':datetime.fromtimestamp(int(row['entry'])/1000,timezone.utc).isoformat(),'exit_utc':datetime.fromtimestamp(int(row['exit'])/1000,timezone.utc).isoformat(),'entry_midpoint':float(account['entry_price'][j]),'exit_midpoint':float(account['exit_price'][j]),'side':int(row['side']),'exit_reason':str(row['reason']),'gross_return':float(row['ret'])}
  votes=legacy_experts[policy][i] if policy in legacy else probabilities
  rows.append({'utc':datetime.fromtimestamp(ms/1000,timezone.utc).isoformat(),'raw_features':{'X':{f'X{j+1}':float(v) for j,v in enumerate(X)},'price_U':{f'U{j+1}':float(v) for j,v in enumerate(U)},'L1_L':{f'L{j+1}':float(v) for j,v in enumerate(L)},'units':'X1–X4 are dimensionless T/Z/J/R; U values are inherited price transforms; L1 and L6 are dimensionless imbalance/change, L7 is log-depth change, L8 is basis-point spread change'},'signals':signal.tolist(),'active':(signal!=0).tolist(),'scales':[x['scale'] for x in heads],'gains':[x['gain'] for x in heads],'expert_probabilities':probabilities.tolist(),'aggregate_probabilities':{pname:float(P[models5b.POLICIES.index(pname)]) for pname in ('F4','Z6','F6','K4','K6','ACT6')},'old_control_probabilities':{k:float(v[i]) for k,v in legacy.items()},'selected_policy':a.policy,'weights':weights,'neutral_weight':neutral,'effective_votes':[float(w*v) for w,v in zip(weights,votes)],'posterior_diagnostic_only':q[qi].tolist(),'breakout_probability':b,'direction_probability':p,'joint_probabilities':{'upper':b*p,'lower':b*(1-p),'neither':1-b},'conditions':{'scheduled':bool(account['scheduled'][i]),'screen_pass':b>=.2,'available':bool(account['available'][i])},'portfolio':{'position':int(account['position'][i]),'pending':int(account['pending'][i]),'call':int(account['calls'][i]),'order':bool(account['orders'][i]),'equity':float(account['equity'][i])},'trade':trade})
 print(json.dumps({'scope':'private historical decisions; 2023–2025','artifact_scope':a.scope,'key':key.name,'requested_policy':a.policy,'selected_expert':selected,'design_sha256':design,'event':a.event,'count':len(rows),'rows':rows},sort_keys=True,allow_nan=False,indent=2))
if __name__=='__main__':main()
