"""Guarded, read-only historical decision inspection entry point."""
import argparse,hashlib,json,sys
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE));import guard_identity6a,scope6a
STOP=1767225600000

def parse(argv):
 p=argparse.ArgumentParser();p.add_argument('--year',type=int,required=True,choices=(2023,2024,2025));p.add_argument('--seed',type=int,required=True,choices=(42,43,44));p.add_argument('--policy',default='P',choices=('G','GC','H','S','P'));p.add_argument('--compare',default='G',choices=('G','GC','H','S','P'));p.add_argument('--event',default='entry',choices=('all','entry','abstention','changed-call','veto','flip','blocked','timeout','fallback'));p.add_argument('--timestamp');p.add_argument('--last',type=int,default=10);p.add_argument('--reference',choices=('F6',));p.add_argument('--synthetic-fixture',action='store_true');a=p.parse_args(argv)
 if not 1<=a.last<=100:raise ValueError('last must be between 1 and 100')
 if a.timestamp:
  try:dt=datetime.fromisoformat(a.timestamp.replace('Z','+00:00'))
  except ValueError:raise ValueError('timestamp must be ISO-8601 UTC')
  if dt.tzinfo is None or dt.utcoffset().total_seconds()!=0:raise ValueError('timestamp must be UTC')
  a.ms=int(dt.timestamp()*1000)
  if a.ms>=STOP:raise ValueError('reserved 2026 timestamp is forbidden')
  if dt.year!=a.year:raise ValueError('timestamp outside selected year')
 else:a.ms=None
 if a.synthetic_fixture and a.reference:raise ValueError('synthetic and historical reference are exclusive')
 return a

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for x in iter(lambda:f.read(1048576),b''):h.update(x)
 return h.hexdigest()
def read_account(folder,kind,key):
 rec=json.loads((folder/'COMMIT.json').read_text());p=folder/'arrays.npz'
 if rec.get('key')!=key or rec.get('kind')!=kind or rec.get('arrays_sha256')!=sha(p) or rec.get('binding_sha256')!=sha(folder/'binding.json'):raise ValueError('account commitment')
 with np.load(p,allow_pickle=False) as z:return {k:z[k] for k in z.files}
def mask_event(a,left,right,account,trades):
 if a.event=='all':return np.ones(len(left),bool)
 if a.event=='entry':return np.isin(np.arange(len(left)),trades['index'])
 if a.event=='abstention':return left==0
 if a.event=='changed-call':return left!=right
 if a.event=='veto':return (left==0)&(right!=0)
 if a.event=='flip':return (left*right)==-1
 if a.event=='blocked':return (left!=0)&~account['available']
 if a.event=='timeout':return np.isin(np.arange(len(left)),trades['index'][trades['reason']=='timeout'])
 if a.event=='fallback':return np.zeros(len(left),bool)
 raise ValueError('unknown event')

def main(argv):
 a=parse(argv)
 if not guard_identity6a.guarded():raise RuntimeError('verified resource guard required')
 if a.synthetic_fixture:
  base=ROOT/'tmp/synthetic_inspection';data=base/'case.json';marker=json.loads((base/'COMMIT.json').read_text())
  if marker.get('scope')!='synthetic_only' or marker.get('sha256')!=sha(data):raise ValueError('synthetic inspection commitment')
  v=json.loads(data.read_text());rows=[r for r in v['rows'] if (a.ms is None or r['timestamp_ms']==a.ms) and (a.event=='all' or a.event in r['events'])][-a.last:]
  return {'scope':'synthetic_only','policy':'P','count':len(rows),'rows':rows,'module_origin':str(Path(__file__).resolve())}
 if a.reference=='F6':
  parent=scope6a.parent5b(ROOT);fold=a.year-2022;key=f'fold{fold}_e{a.seed}';p=parent/'forecasts'/key;commit=json.loads((p/'COMMIT.json').read_text())
  if commit['arrays_sha256']!=sha(p/'arrays.npz') or commit['binding_sha256']!=sha(p/'binding.json'):raise ValueError('F6 forecast commitment')
  with np.load(p/'arrays.npz',allow_pickle=False) as z:t=z['timestamp'];b=z['breakout'];direction=z['policies'][:,8];signal=z['signals'];heads=z['experts']
  key+='_F6_p20';out=read_account(parent/'accounts'/key,'annual_account',key)
  if np.any(t>=STOP) or len(t)!=len(out['calls']):raise ValueError('F6 clock')
  left=out['calls'];mask=mask_event(a,left,left,out,out['trades'])
  if a.ms is not None:mask&=t==a.ms
  rows=[]
  for i in np.flatnonzero(mask)[-a.last:]:
   tr=out['trades'][out['trades']['index']==i];rows.append({'timestamp_ms':int(t[i]),'utc':datetime.fromtimestamp(int(t[i])/1000,timezone.utc).isoformat(),'breakout':float(b[i]),'signals':signal[i].tolist(),'expert_probabilities':heads[i].tolist(),'direction_probability':float(direction[i]),'raw_call':int(left[i]),'available':bool(out['available'][i]),'order':bool(out['orders'][i]),'position':int(out['position'][i]),'equity':float(out['equity'][i]),'trade':None if not len(tr) else {k:tr[0][k].item() for k in tr.dtype.names}})
  return {'scope':'authenticated_parent_F6_reference','year':a.year,'seed':a.seed,'count':len(rows),'rows':rows,'module_origin':str(Path(__file__).resolve())}
 import design6a,production6a,store6a
 from registry6a import Key,POLICIES
 design,config=production6a.configuration();lock=ROOT/'receipts/ACCOUNT_LOCK.json'
 if not lock.is_file() or json.loads(lock.read_text()).get('status')!=scope6a.status('pass_all_45_accounts_locked'):raise ValueError('all 45 production accounts must be locked before inspection')
 fold=a.year-2022;ff=ROOT/'forecasts'/f'fold{fold}';fb=json.loads((ff/'binding.json').read_text());forecasts=store6a.verify_arrays(ff,'phase6a_forecast',f'fold{fold}',fb)
 if forecasts is None or fb.get('design_sha256')!=design:raise ValueError('forecast commitment')
 t=forecasts['timestamp'];prob=forecasts['probabilities'];heads=forecasts['heads'];leftkey=Key(fold,a.seed,a.policy);rightkey=Key(fold,a.seed,a.compare);accounts={}
 for key in (leftkey,rightkey):
  folder=ROOT/'accounts'/key.name;binding=json.loads((folder/'binding.json').read_text());account=store6a.verify_arrays(folder,'phase6a_annual_account',key.name,binding)
  if account is None or binding.get('design_sha256')!=design or binding.get('config_sha256')!=config or binding.get('forecast_commit_sha256')!=sha(ff/'COMMIT.json'):raise ValueError('inspection account binding')
  accounts[key.policy]=account
 left=accounts[a.policy];right=accounts[a.compare];calls=left['calls'];mask=mask_event(a,calls,right['calls'],left,left['trades'])
 if a.ms is not None:mask&=t==a.ms
 fitpath=ROOT/'fits'/f'fold{fold}';fitbinding=json.loads((fitpath/'binding.json').read_text());fit=store6a.verify(fitpath,'phase6a_fit',f'fold{fold}',fitbinding)
 if fit is None or fitbinding.get('design_sha256')!=design or fb.get('fit_commit_sha256')!=sha(fitpath/'COMMIT.json'):raise ValueError('inspection fit binding')
 parent=scope6a.parent5b(ROOT);H=scope6a.parent5a(ROOT);hp=H/'hmm'/f'fold{fold}'/'filtered.npz';hm=json.loads((hp.parent/'FILTERED.json').read_text())
 if sha(hp)!=hm['arrays_sha256'] or fb.get('state_sha256')!=sha(hp):raise ValueError('inspection state binding')
 with np.load(hp,allow_pickle=False) as z:qt=z['timestamp'];q=z['q']
 pos=np.searchsorted(qt,t)
 if np.any(pos>=len(qt)) or not np.array_equal(qt[pos],t):raise ValueError('inspection state clock')
 q=q[pos];signals=[];times=[]
 for month in range(1,13):
  name=f'{a.year:04d}-{month:02d}';path=parent/'features'/f'{name}.npz';rec=json.loads((parent/'receipts/features'/f'{name}.json').read_text())
  if sha(path)!=rec['output_sha256'] or fb['monthly_signal_sha256'][month-1]!=rec['output_sha256']:raise ValueError('inspection signal binding')
  with np.load(path,allow_pickle=False) as z:times.append(z['timestamp']);signals.append(z[f'signal_fold{fold}'])
 if not np.array_equal(np.concatenate(times),t):raise ValueError('inspection signal clock')
 signals=np.concatenate(signals)
 if a.event=='fallback':
  records=fit['support_records'];kind={'H':'H','S':'S','P':'S'}.get(a.policy)
  mask=np.zeros(len(t),dtype=bool)
  if kind:
   bad=np.zeros((6,6),bool)
   for rec in records:
    if rec['kind']==kind and rec['state'] is not None:bad[rec['expert']-1,rec['state']]=rec['reason']!='supported'
   dominant=np.argmax(q,axis=1);mask=np.any((signals!=0)&bad[:,dominant].T,axis=1)
  if a.ms is not None:mask&=t==a.ms
 source=parent/'forecasts'/f'fold{fold}_e{a.seed}';cm=json.loads((source/'COMMIT.json').read_text())
 if sha(source/'arrays.npz')!=cm['arrays_sha256'] or sha(source/'binding.json')!=cm['binding_sha256']:raise ValueError('inspection breakout commitment')
 with np.load(source/'arrays.npz',allow_pickle=False) as z:bt=z['timestamp'];b=z['breakout']
 if not np.array_equal(bt,t):raise ValueError('inspection breakout clock')
 rows=[]
 def detail(policy,i):
  index=POLICIES.index(policy);head_index={'G':0,'GC':0,'H':1,'S':2,'P':3}[policy];probability=float(prob[i,index]);expert=heads[i,head_index];alpha=float(fit['alpha']['alpha']) if policy=='GC' else 1.;gname={'G':'global','GC':'global','H':'hard','S':'soft','P':'pooled'}[policy];state=accounts[policy];tr=state['trades'][state['trades']['index']==i];bb=float(b[i])
  return {'probability':probability,'joint':[bb*probability,bb*(1-probability),1-bb],'gains':fit[gname],'support_records':[x for x in fit['support_records'] if x['kind']==({'H':'H','S':'S','P':'S'}.get(policy,'G'))],'alpha':alpha,'expert_probabilities':expert.tolist(),'centered_contributions':((expert-.5)*alpha/6).tolist(),'raw_call':int(state['calls'][i]),'available':bool(state['available'][i]),'order':bool(state['orders'][i]),'position':int(state['position'][i]),'pending':int(state['pending'][i]),'wealth':float(state['equity'][i]),'trade':None if not len(tr) else {k:tr[0][k].item() for k in tr.dtype.names}}
 for i in np.flatnonzero(mask)[-a.last:]:rows.append({'timestamp_ms':int(t[i]),'utc':datetime.fromtimestamp(int(t[i])/1000,timezone.utc).isoformat(),'breakout':float(b[i]),'signals':signals[i].tolist(),'scales':fit['scale'],'state_probability':q[i].tolist(),'arms':{name:detail(name,i) for name in dict.fromkeys((a.policy,a.compare))}})
 return {'scope':'locked_phase6a_historical_accounts','year':a.year,'seed':a.seed,'policy':a.policy,'compare':a.compare,'count':len(rows),'rows':rows,'fallback_filter_basis':'dominant state and active signal','module_origin':str(Path(__file__).resolve())}
if __name__=='__main__':print(json.dumps(main(sys.argv[1:]),sort_keys=True,allow_nan=False),flush=True)
