"""Compare private inspector outputs with authenticated saved historical records."""
import collections,hashlib,json,re,sys
from datetime import datetime
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
import numpy as np
from worker5a import Context
ctx=Context();P4A=ROOT.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';P4B=ROOT.parent/'gate_hierarchical_moe_phase4b_20261225T084552Z'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def same(x,y,label):
 if not np.array_equal(np.asarray(x),np.asarray(y)):raise ValueError('private row mismatch '+label)
cases=read(HERE/'private/inspection_rows.json');lock=read(ROOT/'receipts/annual/ALL_VERIFIED.json');records={r['key']:r for r in lock['records']};sc=read(ROOT/'SCIENCE_COMPLETE.json')
if sha(ROOT/'receipts/annual/ALL_VERIFIED.json')!=sc['annual_lock_sha256']:raise ValueError('lock identity')
groups=collections.defaultdict(list)
for case in cases:
 m=re.fullmatch(r'fold([123])_e(42|43|44)_g(42|43|44)_(X1H?)_([AN])_p20',case['key'])
 if not m:raise ValueError('foreign key')
 groups[m.groups()].extend(case['rows'])
count=0
for (f,e,g,c,a),rows in groups.items():
 if not ctx.guard():raise RuntimeError('lost guard')
 fold=int(f);base=P4A/'forecasts'/f'fold{f}_seed{e}';commit=read(base/'COMMIT.json');bank=base/'E.npz'
 if sha(bank)!=commit['E_sha256']:raise ValueError('bank hash')
 with np.load(bank,allow_pickle=False) as z:t=z['timestamp'];experts=z['P_B1'];B=z['B']
 fp=ROOT/'hmm'/f'fold{f}'/'filtered.npz';fm=read(fp.parent/'FILTERED.json')
 if sha(fp)!=fm['arrays_sha256']:raise ValueError('posterior hash')
 with np.load(fp,allow_pickle=False) as z:qt=z['timestamp'];q=z['q'];reset=z['reset']
 ep=ROOT/'data/hmm_emissions.npz';emcommit=read(ROOT/'receipts/hmm_clock_join.json')
 if sha(ep)!=emcommit['output_sha256']:raise ValueError('emission hash')
 with np.load(ep,allow_pickle=False) as z:et=z['timestamp'];raw=z['raw']
 streams={}
 for cond in ('X1','X1H'):
  name=f'fold{f}_e{e}_g{g}_{cond}_{a}_p20';rec=records[name]
  if cond=='X1' and e==g:
   forecast=bank;marker=base/'COMMIT.json';wn='w_X1_'+a;pn='p_X1_'+a;account=P4A/'cells'/f'fold{f}_seed{e}'/'accounts'/f'X1_{a}_p20'/'account.npz'
  elif cond=='X1':
   forecast=P4B/'forecasts'/name/'forecast.npz';marker=forecast.parent/'COMMIT.json';wn='weights';pn='p';account=P4B/'accounts'/name/'account.npz'
  else:
   forecast=ROOT/'forecasts'/name/'forecast.npz';marker=forecast.parent/'COMMIT.json';wn='weights';pn='p';account=ROOT/'accounts'/name/'account.npz'
  if sha(marker)!=rec['forecast_commit_sha256'] or sha(account)!=rec['account_sha256']:raise ValueError('locked source hash '+name)
  if cond!='X1' or e!=g:
   if sha(forecast)!=read(marker)['forecast_sha256']:raise ValueError('forecast hash '+name)
  with np.load(forecast,allow_pickle=False) as z:tt=z['timestamp'];w=z[wn];p=z[pn]
  if not np.array_equal(t,tt):raise ValueError('forecast clock')
  with np.load(account,allow_pickle=False) as z:acct={n:z[n].copy() for n in ('available','calls','orders','position','pending','scheduled','trades')}
  streams[cond]=(w,p,acct)
 for row in rows:
  ts=int(datetime.fromisoformat(row['utc']).timestamp()*1000);i=int(np.searchsorted(t,ts));qi=int(np.searchsorted(qt,ts));ei=int(np.searchsorted(et,ts))
  if i>=len(t) or qi>=len(qt) or ei>=len(et) or int(t[i])!=ts or int(qt[qi])!=ts or int(et[ei])!=ts:raise ValueError('exact clock mismatch')
  same(row['expert_probabilities'],experts[i],'experts');same(row['state_posterior'],q[qi],'posterior');same(row['reset'],bool(reset[qi]),'reset');same([row['emissions']['log_volatility'],row['emissions']['signed_displacement_10m']],raw[ei],'emissions');same(row['breakout_probability'],B[i],'breakout')
  for cond,(w,p,_) in streams.items():same(row['matched_gates'][cond]['weights'],w[i],'weights');same(row['matched_gates'][cond]['direction_probability'],p[i],'prediction')
  acct=streams[c][2]
  for field in ('available','position','pending','scheduled'):same(row['account_state'][field],acct[field][i],field)
  same(row['decision_call'],acct['calls'][i],'decision');same(row['submitted_action'],int(acct['calls'][i]) if acct['orders'][i] else None,'order')
  lo=float(np.min(experts[i]));hi=float(np.max(experts[i]));screen=float(B[i])>=.2 and bool(acct['scheduled'][i]);reachable=[]
  if screen and lo<=.45:reachable.append('short')
  if not screen or (hi>.45 and lo<.55):reachable.append('abstain')
  if screen and hi>=.55:reachable.append('long')
  if row['accessible_actions']!=reachable:raise ValueError('reachable actions')
  trades=acct['trades'];found=trades[trades['index']==i]
  if len(found)>1 or (row['fill'] is None)!=(len(found)==0):raise ValueError('fill mismatch')
  if len(found):
   z=found[0];same(row['fill']['side'],z['side'],'fill side');same(row['fill']['exit_reason'],str(z['reason']),'exit reason');same(row['fill']['gross_return'],z['ret'],'trade return')
  count+=1
result={'status':'pass_independent_inspection_record_comparison','rows_checked':count,'unique_key_groups':len(groups),'fields':['emissions','reset','posterior','expert_probabilities','breakout','matched_weights','matched_forecasts','account_state','decision','submitted_action','reachable_actions','fill_side','exit_reason','return'],'original_launcher_modified':False,'scope':'authenticated pre-2026 saved artifacts; rows remain private'}
with (HERE/'INSPECTION_COMPARE.json').open('x') as out:json.dump(result,out,sort_keys=True,indent=2);out.write('\n')
print(json.dumps(result,sort_keys=True),flush=True)
