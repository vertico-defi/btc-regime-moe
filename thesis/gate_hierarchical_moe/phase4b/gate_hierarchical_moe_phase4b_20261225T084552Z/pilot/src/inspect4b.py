"""Read-only local historical decision inspector; never accesses E labels."""
import argparse,json
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import annual_lock4b,context4b
from cross_keys import Key

EXPERT_NAMES=('T','Z','J','R','P_log_v','P_abs_T','P_abs_Z','I_rev','D',*(f'u{i}' for i in range(1,9)))
GATE_NAMES=('P_log_v','P_abs_T','P_abs_Z','I_rev','D',*(f'u{i}' for i in range(1,9)),*(f'l{i}' for i in range(1,9)))

def _utc(ms):return datetime.fromtimestamp(int(ms)/1000,timezone.utc).isoformat(timespec='milliseconds').replace('+00:00','Z')
def _ms(text):
 try:d=datetime.fromisoformat(text.replace('Z','+00:00'))
 except ValueError as e:raise argparse.ArgumentTypeError('timestamp must be ISO 8601 with UTC offset') from e
 if d.tzinfo is None or d.utcoffset() is None:raise argparse.ArgumentTypeError('timestamp must include UTC offset')
 return int(d.timestamp()*1000)
def _sha(p):return annual_lock4b.sha(p)
def _read(p):
 p=Path(p)
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing inspection input')
 return json.loads(p.read_bytes())
def _guard(ctx):
 if ctx.guard() is not True:raise RuntimeError('inspector requires the protected worker')

def _indices(event,t,account):
 if event=='all':return np.arange(len(t),dtype=np.int64)
 if event in ('entry','exit'):return account['trades']['index'].astype(np.int64,copy=False)
 if event=='blocked':return np.flatnonzero((account['calls']!=0)&~account['available'])
 if event in ('abstention','skip'):return np.flatnonzero(account['calls']==0)
 if event=='unavailable':return np.flatnonzero(~account['available'])
 raise ValueError('unknown inspection event')

def _select(t,account,event,at,last):
 if at is None:return _indices(event,t,account)[-last:]
 # An explicit time identifies the decision directly, independently of the
 # default entry filter. Only exact authenticated minute keys are accepted.
 pos=int(np.searchsorted(t,at))
 return np.array([pos],dtype=np.int64) if pos<len(t) and int(t[pos])==at else np.empty(0,dtype=np.int64)

def _row(k,E,pred,account,i,event,trade_lookup):
 p=float(pred['p'][i]);b=float(E.b[i]);call=int(account['calls'][i]);available=bool(account['available'][i]);order=bool(account['orders'][i]);pending=int(account['pending'][i]);position=int(account['position'][i]);trade=trade_lookup.get(int(i))
 if not bool(account['scheduled'][i]):reason='year_end_guard'
 elif b<.2:reason='breakout_below_p20'
 elif call==0:reason='direction_neutral'
 elif not available:reason='blocked_position_or_pending'
 elif order and trade is None:reason='order_cancelled_no_fill'
 elif order:reason='filled'
 else:reason='no_order'
 w=pred['weights'][i];P=E.P[i];j={'upper':b*p,'lower':b*(1-p),'neither':1-b}
 out={'decision_utc':_utc(E.t[i]),'fold':k.fold,'upstream_seed':k.e,'gate_seed':k.g,'condition':k.condition,'arm':k.arm,'event_filter':event,
      'inputs':{'expert_standardized':dict(zip(EXPERT_NAMES,map(float,E.X[i]))),'gate_context':dict(zip(GATE_NAMES,map(float,E.H[i])))},
      'breakout_probability':b,'expert_probabilities':list(map(float,P)),'gate_weights':list(map(float,w)),'raw_up_probability':p,'joint_mass':j,
      'decision':{'scheduled':bool(account['scheduled'][i]),'call':call,'available':available,'order_submitted':order,'reason':reason},
      'state':{'position':position,'pending_code':pending,'equity':float(account['equity'][i])}}
 if trade is not None:
  row=account['trades'][trade]
  out['execution']={'entry_utc':_utc(row['entry']),'exit_utc':_utc(row['exit']),'side':int(row['side']),'exit_reason':str(row['reason']),'gross_return':float(row['ret']),'gap_ms':int(row['gap_ms']),'entry_midpoint':float(account['entry_price'][trade]),'exit_midpoint':float(account['exit_price'][trade])}
 return out

def inspect(root,ctx,argv):
 """Print locally; no orders, score labels, data writes, network or live records."""
 _guard(ctx);root=Path(root).absolute()
 if root.resolve()!=root or root.is_symlink():raise ValueError('unsafe inspection workspace')
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('--fold',type=int,required=True,choices=(1,2,3));parser.add_argument('--bank-seed',type=int,required=True,choices=(42,43,44));parser.add_argument('--gate-seed',type=int,required=True,choices=(42,43,44));parser.add_argument('--condition',required=True,choices=('X1','X2'));parser.add_argument('--arm',required=True,choices=('A','N'))
 parser.add_argument('--event',choices=('all','entry','exit','blocked','abstention','skip','unavailable'),default='entry');parser.add_argument('--last',type=int,default=10);parser.add_argument('--at',type=_ms)
 args=parser.parse_args(argv)
 if not 1<=args.last<=100:parser.error('--last must be between 1 and 100')
 k=Key(args.fold,args.bank_seed,args.gate_seed,args.condition,args.arm);design=_sha(root/'DESIGN_FROZEN.json')
 annual_lock4b.verify(root,design)
 lock=_read(root/annual_lock4b.ATTESTATION);records={x['key']:x for x in lock['records']}
 if len(records)!=108 or k.name not in records:raise ValueError('annual lock lacks inspection key')
 parent=context4b.Parent(root,ctx.guard);E=parent.evaluation(k);record=records[k.name]
 if k.inherited:
  folder=parent.parent/'cells'/k.upstream/'accounts'/k.policy.replace('|','_');forecast=parent.parent/'forecasts'/k.upstream/'COMMIT.json';pred={'timestamp':E.t,'B':E.b,'weights':E.w_ref,'p':E.p_ref}
 else:
  folder=root/'accounts'/k.name;forecast=root/'forecasts'/k.name/'COMMIT.json';f=_read(forecast);array=forecast.parent/'forecast.npz'
  if _sha(array)!=f.get('forecast_sha256'):raise ValueError('inspection forecast changed')
  with np.load(array,allow_pickle=False) as z:pred={name:z[name].copy() for name in ('timestamp','B','weights','p')}
 if _sha(forecast)!=record['forecast_commit_sha256'] or _sha(folder/'COMMIT.json')!=record['account_commit_sha256'] or _sha(folder/'account.npz')!=record['account_sha256']:raise ValueError('inspection provenance changed')
 n=len(E.t)
 if not np.array_equal(pred['timestamp'],E.t) or not np.array_equal(pred['B'],E.b) or pred['weights'].shape!=(n,4) or pred['p'].shape!=(n,) or not np.array_equal(np.sum(E.P*pred['weights'],axis=1),pred['p']):raise ValueError('inspection forecast mismatch')
 with np.load(folder/'account.npz',allow_pickle=False) as z:
  names=('calls','available','orders','pending','position','scheduled','equity','trades','entry_price','exit_price')
  if not set(names).issubset(z.files):raise ValueError('inspection account schema')
  account={name:z[name].copy() for name in names}
 if any(account[name].shape!=(n,) for name in ('calls','available','orders','pending','position','scheduled','equity')):raise ValueError('inspection state shape')
 trades=account['trades'];idx=trades['index']
 if len(idx)!=len(set(map(int,idx))) or np.any((idx<0)|(idx>=n)) or len(trades)!=len(account['entry_price']) or len(trades)!=len(account['exit_price']):raise ValueError('inspection trade identity')
 trade_lookup={int(i):j for j,i in enumerate(idx)};indices=_select(E.t,account,args.event,args.at,args.last);event='at' if args.at is not None else args.event
 result={'scope':'local historical records only; no E labels or live observations','key':k.name,'event':event,'count':int(len(indices)),'annual_lock_sha256':annual_lock4b.sha(root/annual_lock4b.ATTESTATION),'decisions':[_row(k,E,pred,account,int(i),event,trade_lookup) for i in indices]}
 print(json.dumps(result,sort_keys=True,allow_nan=False,indent=2));return result
