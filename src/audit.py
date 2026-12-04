"""Resumable per-month input quality audit. Does not certify execution labels."""
import argparse, json, calendar, hashlib
from pathlib import Path
import numpy as np
import pandas as pd

PERIOD_NS=30_000_000_000

def levels(series):
    out=np.full((len(series),20),np.nan)
    for i,arr in enumerate(series):
        if arr is not None and len(arr)>=20:
            out[i,:]=np.asarray(arr[:20],dtype=float)
    return out

def inspect_month(gfile,ofile,out,day=None):
    gc=['bar_open','bar_close','book_timestamp','book_available_at','book_age_ns','book_quality','trade_quality','trade_count','bid_price','ask_price','bid_qty','ask_qty']
    oc=['bar_open_utc','bar_close_utc','book_exchange_ts_ms','book_age_ms','book_status','trade_archive_status','trade_count']+[f'{side}_{kind}_{i:02d}' for side in ('bid','ask') for kind in ('px','qty_btc') for i in range(1,21)]
    g=pd.read_parquet(gfile,columns=gc); o=pd.read_parquet(ofile,columns=oc)
    if day is not None:
        start_day=pd.Timestamp(day,tz='UTC'); g=g[(g.bar_close>start_day)&(g.bar_close<=start_day+pd.Timedelta(days=1))].reset_index(drop=True)
    gt=pd.to_datetime(g.bar_close,utc=True); ot=pd.to_datetime(o.bar_close_utc,utc=True)
    if gt.duplicated().any() or ot.duplicated().any(): raise ValueError('duplicate decision timestamps')
    # Full grid also captures missing/duplicate timestamps before the join.
    start=pd.Timestamp(day,tz='UTC') if day else pd.Timestamp(gfile.stem+'-01',tz='UTC'); stop=start+pd.Timedelta(days=1) if day else start+pd.offsets.MonthBegin()
    expected=pd.date_range(start+pd.Timedelta(seconds=30),stop,freq='30s')
    bp,ap,bq,aq=(levels(g[c]) for c in ('bid_price','ask_price','bid_qty','ask_qty'))
    gdepth=np.isfinite(bp).all(1)&np.isfinite(ap).all(1)&np.isfinite(bq).all(1)&np.isfinite(aq).all(1)&(bp>0).all(1)&(ap>0).all(1)&(bq>0).all(1)&(aq>0).all(1)&(np.diff(bp,axis=1)<0).all(1)&(np.diff(ap,axis=1)>0).all(1)&(bp[:,0]<ap[:,0])
    ga=g.book_age_ns.to_numpy(); gtime=(g.book_timestamp<gt)&(g.book_available_at<gt)
    ggood=(g.book_quality=='valid').to_numpy()&gdepth&(ga>0)&(ga<=PERIOD_NS)&gtime.to_numpy()
    op=np.column_stack([o[f'bid_px_{i:02d}'].to_numpy() for i in range(1,21)]); oa=np.column_stack([o[f'ask_px_{i:02d}'].to_numpy() for i in range(1,21)])
    oq=np.column_stack([o[f'{side}_qty_btc_{i:02d}'].to_numpy() for side in ('bid','ask') for i in range(1,21)])
    odepth=np.isfinite(op).all(1)&np.isfinite(oa).all(1)&np.isfinite(oq).all(1)&(op>0).all(1)&(oa>0).all(1)&(oq>0).all(1)&(np.diff(op,axis=1)<0).all(1)&(np.diff(oa,axis=1)>0).all(1)&(op[:,0]<oa[:,0])
    age=o.book_age_ms.to_numpy(); ots=o.book_exchange_ts_ms.to_numpy(); otsgood=np.isfinite(ots)&(ots<ot.astype('int64').to_numpy()/1e6)
    ogood=(o.book_status=='valid_20').to_numpy()&odepth&(age>0)&(age<=30000)&otsgood
    gs=pd.DataFrame({'time':gt,'gate_valid':ggood,'gate_quality':g.book_quality,'gate_depth':gdepth,'gate_time':gtime,'gate_trade_quality':g.trade_quality,'gate_trades':g.trade_count})
    os=pd.DataFrame({'time':ot,'okx_valid':ogood,'okx_status':o.book_status,'okx_depth':odepth,'okx_time':otsgood,'okx_trade_status':o.trade_archive_status,'okx_trades':o.trade_count})
    z=gs.merge(os,on='time',how='outer',validate='one_to_one').sort_values('time'); z['date']=z.time.dt.strftime('%Y-%m-%d')
    z['both_valid']=z.gate_valid.fillna(False)&z.okx_valid.fillna(False)
    daily=z.groupby('date').agg(rows=('time','size'),gate_valid=('gate_valid','sum'),okx_valid=('okx_valid','sum'),both_valid=('both_valid','sum'),gate_trades=('gate_trades','sum'),okx_trades=('okx_trades','sum'))
    report={'period':day or gfile.stem,'gate_rows':len(g),'okx_rows':len(o),'expected_rows':len(expected),'gate_grid_exact':bool(pd.DatetimeIndex(gt).equals(expected)),'okx_grid_exact':bool(pd.DatetimeIndex(ot).equals(expected)), 'gate_invalid':int((~ggood).sum()),'gate_invalid_depth':int((~gdepth).sum()),'gate_invalid_time':int((~gtime).sum()),'gate_invalid_age':int(((ga<=0)|(ga>PERIOD_NS)).sum()),'okx_invalid':int((~ogood).sum()),'okx_invalid_depth':int((~odepth).sum()),'okx_invalid_time':int((~otsgood).sum()),'okx_invalid_age':int(((age<=0)|(age>30000)|~np.isfinite(age)).sum()), 'gate_quality_counts':g.book_quality.value_counts(dropna=False).to_dict(),'gate_trade_quality_counts':g.trade_quality.value_counts(dropna=False).to_dict(),'okx_book_status_counts':o.book_status.value_counts(dropna=False).to_dict(),'okx_trade_status_counts':o.trade_archive_status.value_counts(dropna=False).to_dict(),'daily':json.loads(daily.to_json(orient='index'))}
    tmp=out.with_suffix('.tmp'); tmp.write_text(json.dumps(report,indent=2)); tmp.replace(out)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--root',default='..'); p.add_argument('--output',default='runs/full/audit'); a=p.parse_args(); root=Path(a.root); out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    gate=root/'data/gate/spot/BTC-USDT/monthly'; okx=root/'data/okx/spot/BTC-USDT'; files=sorted(f for f in gate.glob('20??-??.parquet') if f.stem>='2024-10' and (okx/f.name).exists())
    print(json.dumps({'phase':'data_validation','months':len(files),'notice':'Quality audit only; training and target construction are not yet implemented.'}),flush=True)
    for f in files:
        dest=out/(f.stem+'.json')
        if dest.exists(): print('reuse '+f.stem,flush=True); continue
        print('audit '+f.stem,flush=True); inspect_month(f,okx/f.name,dest); print('completed '+f.stem,flush=True)
    for f in sorted((okx/'.staging').glob('20??-??-??.parquet')):
        if f.stem<='2026-07-31': continue
        gf=gate/(f.stem[:7]+'.parquet'); dest=out/(f.stem+'.json')
        if not gf.exists() or dest.exists(): continue
        print('audit staged day '+f.stem,flush=True); inspect_month(gf,f,dest,day=f.stem); print('completed '+f.stem,flush=True)
    print('data_validation finished; full-history training has NOT started',flush=True)
if __name__=='__main__': main()
