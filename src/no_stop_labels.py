"""30s-grid proxy of the original 1000-USDT, 30-minute no-stop long protocol."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np,pandas as pd
from audit import levels
from study import STEP

GROSS=1000.;FEE=.0005;SIZE=20

def buy_asks(p,q,gross=GROSS):
 notional=p*q;prior=np.cumsum(notional,axis=1)-notional;take=np.minimum(np.maximum(gross-prior,0),notional);qty=np.sum(take/p,axis=1);ok=np.isfinite(p).all(1)&np.isfinite(q).all(1)&(p>0).all(1)&(q>0).all(1)&(notional.sum(1)>=gross-1e-8);return qty,ok

def sell_bids(p,q,qty):
 prior=np.cumsum(q,axis=1)-q;take=np.minimum(np.maximum(qty[:,None]-prior,0),q);proceeds=np.sum(take*p,axis=1);ok=np.isfinite(p).all(1)&np.isfinite(q).all(1)&(p>0).all(1)&(q>0).all(1)&(q.sum(1)>=qty-1e-12);return proceeds,ok

def sampled_labels(t,available,valid,ap,aq,bp,bq):
 t=np.asarray(t,dtype='int64');available=np.asarray(available,dtype='float64');valid=np.asarray(valid,bool);n=len(t);idx=np.arange(n);entry=np.minimum(idx+1,n-1);q,depth=buy_asks(ap[entry],aq[entry]);ok=(t[entry]==t+STEP)&valid[entry]&depth&np.isfinite(available[entry])&(available[entry]>=t+500_000)&(available[entry]<t[entry]);status=np.full(n,'unknown_entry',dtype='<U32');status[ok]='active';active=ok.copy();exit_due=np.zeros(n,bool);triggered=np.zeros(n,bool);pnl=np.full(n,np.nan);entry_qty=np.where(ok,q,np.nan);event_step=np.zeros(n,dtype='int16');worst=np.full(n,np.inf)
 # Entry at t+30s, expiry decision t+1830s, delayed exit t+1860s.
 for k in range(1,63):
  if not (active|exit_due).any():break
  j=np.minimum(idx+k,n-1);needed=active|exit_due;grid=(t[j]==t+k*STEP);proceeds,depth=sell_bids(bp[j],bq[j],q);good=grid&valid[j]&depth&np.isfinite(available[j])&(available[j]<t[j])&(~exit_due | (available[j]>=t+(k-1)*STEP+500_000));missing=needed&~good;status[missing]='unknown_path';active[missing]=False;exit_due[missing]=False
  net=(proceeds*(1-FEE)-GROSS*(1+FEE));due=exit_due&good
  if due.any():
   status[due & triggered & (net>=2.)]='target_fill';status[due & triggered & (net<2.)]='target_slipped';status[due & ~triggered]='expiry';pnl[due]=net[due];event_step[due]=k;exit_due[due]=False
  mark=active&good;worst=np.minimum(worst,np.where(mark,net,np.inf));hit=mark&(net>=2.)
  # At expiry grid instant, priority between a simultaneous touch and expiry is unknowable.
  if k==61:
   status[hit]='unknown_deadline_tie';active[hit]=False;expired=active&good;active[expired]=False;exit_due[expired]=True
  else:
   triggered[hit]=True;active[hit]=False;exit_due[hit]=True
 return status,pnl,event_step,np.where(np.isfinite(worst),worst,np.nan),entry_qty

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',default='..');p.add_argument('--out',default='runs/no_stop');a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True);base=Path(a.root)/'data/gate/spot/BTC-USDT/monthly';okx=Path(a.root)/'data/okx/spot/BTC-USDT';parts=[]
 for f in sorted(base.glob('20??-??.parquet')):
  if not ('2024-10'<=f.stem<='2026-06' and (okx/f.name).exists()):continue
  print('read Gate book',f.stem,flush=True);d=pd.read_parquet(f,columns=['bar_close','book_available_at','book_timestamp','book_age_ns','book_quality','trade_quality','bid_price','bid_qty','ask_price','ask_qty']);parts.append(d)
 d=pd.concat(parts,ignore_index=True);t=pd.to_datetime(d.bar_close,utc=True).astype('int64').to_numpy()//1000;assert (np.diff(t)>0).all();available=pd.to_datetime(d.book_available_at,utc=True).astype('int64').to_numpy()/1000;ap,aq,bp,bq=[levels(d[c]) for c in ('ask_price','ask_qty','bid_price','bid_qty')];valid=d.book_quality.eq('valid').to_numpy()&d.trade_quality.isin(['observed','verified_zero']).to_numpy()&(d.book_timestamp<d.bar_close).to_numpy()&(d.book_available_at<d.bar_close).to_numpy()&(d.book_age_ns.to_numpy()>0)&(d.book_age_ns.to_numpy()<=30e9)&(bp[:,0]<ap[:,0])&np.all(np.diff(bp,axis=1)<0,axis=1)&np.all(np.diff(ap,axis=1)>0,axis=1);print('phase=no_stop_label_generation',len(t),flush=True);status,pnl,event,worst,qty=sampled_labels(t,available,valid,ap,aq,bp,bq);pd.DataFrame({'t':t,'status':status,'pnl_usdt':pnl,'exit_step':event,'worst_usdt':worst,'qty_btc':qty}).to_parquet(out/'sampled_labels.parquet',index=False);counts=pd.DataFrame({'month':pd.to_datetime(t,unit='us',utc=True).strftime('%Y-%m'),'status':status}).value_counts().rename('count').reset_index();counts.to_csv(out/'sampled_label_counts.csv',index=False);print(json.dumps({'phase':'no_stop_labels_complete','counts':pd.Series(status).value_counts().to_dict(),'warning':'30-second sampled proxy; not continuous 500ms sequence-verified fills'},indent=2),flush=True)
if __name__=='__main__':main()
