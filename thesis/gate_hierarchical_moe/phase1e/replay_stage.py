"""One independent causal gross account on the verified 100-ms midpoint grid."""
from pathlib import Path
import sys,json,time,os
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';sys.path.insert(1,str(A));from decimal_midpoint import DecimalMidpoint
from simulator import replay
BASE=1625097600000;ARMS=('P0','P1','P2','Q','QD')
def ms(v):return int(pd.Timestamp(v).timestamp()*1000)
def clean(x):
 if isinstance(x,dict):return {str(k):clean(v) for k,v in x.items()}
 if isinstance(x,(tuple,list)):return [clean(v) for v in x]
 if isinstance(x,np.generic):return clean(x.item())
 if isinstance(x,float) and not np.isfinite(x):return None
 return x

def run_path(fold,seed,arm,mode,*,pilot_days=None,dest=None):
 spec=json.loads((A/'split_manifest.json').read_text())['folds'][fold-1];lo,hi=map(ms,spec['E']);hi=lo+pilot_days*86400000 if pilot_days else hi;dest=Path(dest) if dest else P/f'runs/fold{fold}_seed{seed}/{mode}_{arm}';dest.mkdir(parents=True,exist_ok=True);target=dest/'COMPLETE.json'
 if target.exists():
  x=json.loads(target.read_text());assert x['fold']==fold and x['seed']==seed and x['arm']==arm and x['mode']==mode and x['end']==hi and x['complete'];print('REUSE_PATH',fold,seed,arm,mode,flush=True);return x
 direction=np.load(P/f'data/fold{fold}_direction.npz');br=np.load(P/f'data/fold{fold}_seed{seed}_breakout.npz');assert np.array_equal(direction['timestamp'],br['timestamp']);mask=direction['timestamp']<hi;t=direction['timestamp'][mask];bp=br[mode][mask].astype(float);probs=direction[mode][mask,ARMS.index(arm)];assert len(t)>0 and np.isfinite(bp).all() and np.isfinite(probs).all();assert ((0<=bp)&(bp<=1)&(0<=probs)&(probs<=1)).all();joint=np.column_stack((bp*probs,bp*(1-probs),1-bp));assert np.allclose(joint.sum(axis=1),1,atol=1e-12)
 transform=json.loads((A/f'runs/phase1/fold{fold}_seed{seed}/transforms.json').read_text());cutoff=transform['training_hit_prevalence'];mid=np.memmap(ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64');i=(lo-BASE)//100;j=(hi-BASE)//100;exact=DecimalMidpoint();decisions={int(x//100):(float(b),float(q)) for x,b,q in zip(t,bp,probs)};started=time.monotonic();print('PATH_START',fold,seed,arm,mode,'pilot_days',pilot_days,flush=True);r=replay(mid[i:j],decisions,cutoff,start_slot=lo//100,end_boundary_price=None,decimal_direction=exact.direction,grid_origin_ms=0)
 if not r['complete']:raise RuntimeError('unresolved path '+str((fold,seed,arm,mode,r.get('reason'),r.get('error'))))
 trades=r['trades'];events=r['events'];opens=[e for e in events if e[1]=='entry'];closes=[e for e in events if e[1] in ('exit','gap_close')];assert len(opens)==len(closes)==len(trades) and r['turnover']==len(opens)+len(closes);assert abs(1+sum(x['pnl'] for x in trades)-r['equity'])<1e-8
 marks={int(k):float(v) for k,v in r['utc_boundary_equity'].items()};valid={int(k):bool(v) for k,v in r['utc_boundary_valid'].items()};cash_recovered=[]
 for day,okay in valid.items():
  if okay:continue
  slot=day*864000;holding=[q for q in trades if q['entry_slot']<slot<=q['exit_slot']]
  if holding:raise RuntimeError('unpriced open position at UTC boundary '+str(day))
  cash=1+sum(q['pnl'] for q in trades if q['exit_slot']<slot);assert abs(cash-marks[day])<1e-8;cash_recovered.append(day)
 slots=t//100;et=np.array([q['entry_slot'] for q in trades],dtype=np.int64);xt=np.array([q['exit_slot'] for q in trades],dtype=np.int64);assert len(et)==len(xt) and np.all(et<=xt) and (len(et)<2 or np.all(et[1:]>xt[:-1]));last=np.searchsorted(et,slots,side='right')-1;has=last>=0;opened=has.copy();opened[has]=slots[has]<xt[last[has]];position=np.zeros(len(t),dtype=np.int8);equity=np.empty(len(t));pnl=np.array([q['pnl'] for q in trades]);cum=np.r_[0,np.cumsum(pnl)];ended=np.searchsorted(xt,slots,side='right');equity[:]=1+cum[ended];
 if opened.any():
  ids=last[opened];side=np.array([q['side'] for q in trades],dtype=np.int8);price=np.array([q['entry_price'] for q in trades]);initial=np.array([q['entry_equity'] for q in trades]);position[opened]=side[ids];quote=mid[(t[opened]-BASE)//100];assert np.isfinite(quote).all();equity[opened]=initial[ids]+side[ids]*initial[ids]/price[ids]*(quote-price[ids])
 just_closed=np.isin(slots,xt);scheduled=(t+600200<hi);flat=(position==0)&~just_closed;action=np.where((bp>=cutoff)&(probs>=.55),1,np.where((bp>=cutoff)&(probs<=.45),-1,0));orders=scheduled&flat&(action!=0);event_entries=np.array([e[0] for e in opens]);event_cancels=np.array([e[0] for e in events if e[1]=='cancel_entry']);assert np.array_equal(np.sort(np.r_[event_entries,event_cancels]),np.sort(slots[orders]+1)),(fold,seed,arm,mode,'orders mismatch')
 daymarks=sorted(marks);daily=[]
 for a,b in zip(daymarks,daymarks[1:]):
  assert b==a+1;daily.append({'day':a,'return':marks[b]/marks[a]-1,'quote_start_valid':valid[a],'quote_end_valid':valid[b]})
 D=direction['D'][mask];low=direction['low'][mask];zero=(direction['T'][mask]*direction['Z'][mask])==0;group=np.where(zero,0,np.where(D,np.where(low,1,2),np.where(low,3,4))).astype(np.int8);gstats=[];cancel_set=set(event_cancels.tolist())
 for g in range(5):
  q=group==g;gg=[]
  for tr in trades:
   idx=np.searchsorted(slots,tr['entry_slot']-1);assert idx<len(slots) and slots[idx]==tr['entry_slot']-1
   if group[idx]==g:gg.append(tr)
  exits={}
  for reason in ('hit','timeout','gap'):
   vals=[z for z in gg if z['reason']==reason];exits[reason]={'count':len(vals),'account_pnl_sum':sum(z['pnl'] for z in vals),'additive_trade_log_return':sum(np.log1p(z['return']) for z in vals if z['return']>-1)}
  gstats.append({'group':g,'eligible':int(q.sum()),'scheduled_allowed':int((q&scheduled).sum()),'B_pass':int((q&(bp>=cutoff)).sum()),'direction_pass':int((q&((probs>=.55)|(probs<=.45))).sum()),'both_pass':int((q&(action!=0)).sum()),'actual_flat_opportunities':int((q&flat&scheduled).sum()),'orders':int((q&orders).sum()),'fills':len(gg),'cancels':int(sum((slots[k]+1) in cancel_set for k in np.flatnonzero(q&orders))),'exposure_decision_minutes':int((q&(position!=0)).sum()),'exits':exits})
 pending_exit=np.isin(slots+1,np.array([z['exit_slot'] for z in trades if z['reason']!='gap'],dtype=np.int64));pending=np.where(orders,1,np.where(pending_exit,2,0)).astype(np.int8)
 trace=dest/'decision_trace.npz';tmp=dest/'decision_trace.tmp.npz';np.savez_compressed(tmp,timestamp=t,B=bp,direction=probs,position=position,pending=pending,equity=equity,scheduled=scheduled,flat_opportunity=flat,order=orders,group=group);os.replace(tmp,trace)
 r.update(fold=fold,seed=seed,arm=arm,mode=mode,start=lo,end=hi,pilot=bool(pilot_days),daily_returns=daily,cash_recovered_days=cash_recovered,group_stats=gstats,decision_count=len(t),elapsed_seconds=time.monotonic()-started,equity_encoding='decision marks plus entry/exit ledger and hashed 100ms source grid; piecewise constant inventory reconstructs every fine-grid mark');tmp=dest/'COMPLETE.tmp';tmp.write_text(json.dumps(clean(r),allow_nan=False));os.replace(tmp,target);print('PATH_COMPLETE',fold,seed,arm,mode,'seconds',round(r['elapsed_seconds'],1),'trades',len(trades),flush=True);return r
