"""Read-only inspection of committed Phase 4A historical decisions."""
import argparse,json
from datetime import datetime,timezone
import numpy as np
from inputs4a import ROOT
from registry4a import CONDITIONS,ARMS,SCREENS,canonical
from evaluation4a import _cell
from feature_stage4a import sha
from model_inputs4a import inputs

EVENTS=('entry','blocked','skip','exit','unavailable','disagreement')
BANK={'X0':'B0','X1':'B1','X2':'B1','X3':'B3'}

def parse(args):
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--year',type=int,required=True,choices=(2023,2024,2025));p.add_argument('--seed',type=int,required=True,choices=(42,43,44));p.add_argument('--condition',required=True,choices=CONDITIONS);p.add_argument('--arm',required=True,choices=ARMS);p.add_argument('--screen',required=True,choices=SCREENS);p.add_argument('--compare',choices=CONDITIONS);p.add_argument('--event',choices=EVENTS,default='entry');p.add_argument('--last',type=int,default=10);p.add_argument('--at')
 out=p.parse_args(args)
 if not 1<=out.last<=100:raise ValueError('--last must be between 1 and 100')
 if out.event=='disagreement' and not out.compare:raise ValueError('disagreement requires --compare')
 if out.at:
  x=datetime.fromisoformat(out.at.replace('Z','+00:00'))
  if x.tzinfo is None or x.utcoffset().total_seconds()!=0 or x.year!=out.year:raise ValueError('--at must be UTC within the requested historical year')
  out.at_ms=int(x.timestamp()*1000)
 else:out.at_ms=None
 return out

def _account(fold,seed,key):
 c=canonical(*key);path=ROOT/f'cells/fold{fold}_seed{seed}/accounts'/'_'.join(c)/'account.npz'
 with np.load(path,allow_pickle=False) as z:return {k:z[k] for k in ('calls','orders','trades','position','pending','available')}

def _features(fold,t):
 dt=datetime.fromtimestamp(t/1000,timezone.utc);month=dt.strftime('%Y-%m');f=ROOT/'features'/f'{month}.npz';r=json.loads((ROOT/'features'/f'{month}.json').read_text())
 if sha(f)!=r['sha256']:raise ValueError('feature artifact changed')
 with np.load(f,allow_pickle=False) as z:
  all_t=z['timestamp'];i=np.searchsorted(all_t,t)
  if i>=len(all_t) or all_t[i]!=t:raise ValueError('timestamp absent from monthly clock')
  available=bool(z['common'][i]);eligible=bool(z['eligible'][i]);selected=z['selected_timestamp'];j=np.searchsorted(selected,t)
  if not available:return {'original_eligible':eligible,'common_available':False},None
  if j>=len(selected) or selected[j]!=t:raise ValueError('common key not found')
  raw={'X0':z[f'X_fold{fold}'][j].tolist(),'gate_original':z[f'h_fold{fold}'][j].tolist(),'price_extra':z['U'][j].tolist(),'L1_extra':z['L'][j].tolist()}
  return {'original_eligible':eligible,'common_available':True,'raw_features':raw},raw

def _book(t):
 dt=datetime.fromtimestamp(t/1000,timezone.utc);month=dt.strftime('%Y-%m');p=ROOT/'l1_projection'/f'{month}.json';receipt=json.loads((ROOT/'l1_projection'/f'{month}.receipt.json').read_text())
 if sha(p)!=receipt['projection_sha256']:raise ValueError('projection changed')
 rows=json.loads(p.read_bytes());i=(t-rows[0]['utc_ms'])//60000
 if not 0<=i<len(rows) or rows[i]['utc_ms']!=t:raise ValueError('timestamp absent from projection')
 r=rows[i]['row']
 if r is None:return {'valid':False,'reason':'no Gate endpoint'}
 return {'valid':bool(r['valid'] and not r['duplicate']),'duplicate':r['duplicate'],'status':r['status'],'source_age_ms':(t*1000000-r['source_ns'])/1000000 if r['source_ns']>=0 else None,'book':r['book']}

def run(args):
 o=parse(args);fold=o.year-2022;design=ROOT/'DESIGN_FROZEN.json'
 if not design.is_file():raise RuntimeError('No frozen Phase 4A design or production decisions exist')
 _cell(fold,o.seed,sha(design));froot=ROOT/f'forecasts/fold{fold}_seed{o.seed}';source=froot/'E.npz';mark=json.loads((froot/'COMMIT.json').read_text())
 if sha(source)!=mark['E_sha256']:raise ValueError('forecast artifact changed')
 key=(o.condition,o.arm,o.screen);a=_account(fold,o.seed,key);other=_account(fold,o.seed,(o.compare,o.arm,o.screen)) if o.compare else None
 with np.load(source,allow_pickle=False) as z:
  t=z['timestamp'];b=z['B'];canon=canonical(*key);p=z[f'p_{canon[0]}_{canon[1]}'];trades=a['trades'];n=len(t)
  if o.at_ms is not None:
   idx=np.searchsorted(t,o.at_ms)
   if idx>=n or t[idx]!=o.at_ms:
    info,_=_features(fold,o.at_ms);print(json.dumps({'timestamp_utc':o.at,'event':'unavailable',**info,'source':_book(o.at_ms)},allow_nan=False));return
   selected=[int(idx)]
  elif o.event=='entry':selected=[int(x['index']) for x in trades[-o.last:]]
  elif o.event=='exit':selected=[int(x['index']) for x in trades[np.argsort(trades['exit'])][-o.last:]]
  elif o.event=='blocked':selected=np.flatnonzero((a['calls']!=0)&~a['available'])[-o.last:].tolist()
  elif o.event=='skip':selected=np.flatnonzero(a['calls']==0)[-o.last:].tolist()
  elif o.event=='disagreement':selected=np.flatnonzero(a['calls']!=other['calls'])[-o.last:].tolist()
  else:
   unavailable=[]
   for month in range(1,13):
    fp=ROOT/'features'/f'{o.year}-{month:02}.npz';receipt=json.loads(fp.with_suffix('.json').read_text())
    if sha(fp)!=receipt['sha256']:raise ValueError('feature artifact changed')
    with np.load(fp,allow_pickle=False) as q:unavailable.extend(q['timestamp'][~q['common']].tolist())
   for at in unavailable[-o.last:]:
    info,_=_features(fold,int(at));print(json.dumps({'timestamp_utc':datetime.fromtimestamp(at/1000,timezone.utc).isoformat(),'event':'unavailable',**info,'source':_book(int(at))},allow_nan=False))
   return
  scaler_path=ROOT/f'models/fold{fold}_scalers.json'
  if sha(scaler_path)!=mark['spec']['scaler_sha256']:raise ValueError('scaler artifact changed')
  scaler=json.loads(scaler_path.read_text())['scalers'];sc={k:{field:np.asarray(v,dtype=bool if field=='constant' else np.float64) for field,v in values.items()} for k,values in scaler.items()}
  for idx in selected:
   at=int(t[idx]);info,raw=_features(fold,at)
   if not info['common_available']:raise ValueError('committed decision missing common features')
   v=inputs(np.array([raw['X0']]),np.array([raw['gate_original']]),np.array([raw['price_extra']]),np.array([raw['L1_extra']]),sc)[o.condition]
   weights=np.full(4,.25) if o.arm=='F' else z[f'w_{o.condition}_{o.arm}'][idx];expert=z['P_'+BANK[o.condition]][idx]
   value=float(p[idx]);br=float(b[idx]);tr=[x for x in trades if int(x['index'])==idx]
   account_dir=ROOT/f'cells/fold{fold}_seed{o.seed}/accounts'/'_'.join(canon);commit=json.loads((account_dir/'COMMIT.json').read_text());threshold=commit['spec']['cutoff']
   decision={'timestamp_utc':datetime.fromtimestamp(at/1000,timezone.utc).isoformat(),'event':o.event,**info,'source':_book(at),'transformed_expert_inputs':v[0][0].tolist(),'transformed_gate_inputs':v[1][0].tolist(),'breakout_probability':br,'expert_probabilities':expert.tolist(),'gate_weights':weights.tolist(),'direction_probability':value,'joint_probabilities':[br*value,br*(1-value),1-br],'screen':o.screen,'breakout_threshold':threshold,'long_threshold':.55,'short_threshold':.45,'feature_names':{'X0':['T','Z','J','R','P_log_v','P_abs_T','P_abs_Z','I_rev','D'],'price_extra':['u1','u2','u3','u4','u5','u6','u7','u8'],'L1_extra':['l1','l2','l3','l4','l5','l6','l7','l8']},'call':int(a['calls'][idx]),'available':bool(a['available'][idx]),'position':int(a['position'][idx]),'pending':int(a['pending'][idx]),'order':bool(a['orders'][idx])}
   if other is not None:
    ck=canonical(o.compare,o.arm,o.screen);op=float(z[f'p_{ck[0]}_{ck[1]}'][idx]);ow=np.full(4,.25) if o.arm=='F' else z[f'w_{o.compare}_{o.arm}'][idx];oe=z['P_'+BANK[o.compare]][idx]
    decision['comparison']={'condition':o.compare,'direction_probability':op,'joint_probabilities':[br*op,br*(1-op),1-br],'expert_probabilities':oe.tolist(),'gate_weights':ow.tolist(),'call':int(other['calls'][idx]),'position':int(other['position'][idx]),'pending':int(other['pending'][idx])}
   if tr:
    q=tr[0];decision['future_outcome_after_decision']={'entry_utc_ms':int(q['entry']),'exit_utc_ms':int(q['exit']),'side':int(q['side']),'exit_reason':str(q['reason']),'gross_return':float(q['ret'])}
   print(json.dumps(decision,allow_nan=False))
