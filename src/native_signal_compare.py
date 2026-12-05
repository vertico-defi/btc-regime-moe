"""Frozen-forecast native vs sampled replay. Select dates before loading outcomes."""
import argparse, json, sqlite3, sys, tempfile
from pathlib import Path
import numpy as np, pandas as pd

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'studies/gate_archive_opportunities'))
from native import Engine, STATUS, compile_tools
from archive import prepare, ns, NS, DAY, inventory as archive_inventory

OUT=Path('runs/native_signal_compare'); FORE=Path('runs/no_stop')
FOLDS=['2025-07-01','2025-10-01','2026-01-01','2026-04-01']; SEEDS=[11,23,37]; MODELS=['volatility','nonlinear','moe']; KNOWN={'target_fill','target_slipped','expiry'}
def fold(day):return max(f for f in FOLDS if f<=day)
def inventory():
 db=sqlite3.connect((ROOT/'studies/gate_archive_opportunities/work/full/study.sqlite').as_uri()+'?mode=ro',uri=True)
 rows=db.execute("select day,info from scans where day >= '2025-06-30' and day < '2026-07-01' order by day").fetchall();db.close(); scans={d:json.loads(x) for d,x in rows}
 counts={}
 for f in FOLDS:
  # Forecast availability only; outcome columns are deliberately not read here.
  frames=[pd.read_parquet(FORE/f'{f}_{s}_{m}_forecasts.parquet',columns=['t']) for s in SEEDS for m in MODELS]
  ref=frames[0].t.to_numpy();assert all(np.array_equal(z.t.to_numpy(),ref) for z in frames)
  for day,n in pd.Series(pd.to_datetime(ref,unit='us',utc=True).strftime('%Y-%m-%d')).value_counts().items():counts[day]=int(n)
 records=[]
 for day,s in scans.items():
  if day<'2025-07-01':continue
  previous=(pd.Timestamp(day)-pd.Timedelta(days=1)).strftime('%Y-%m-%d');src=s['source'];quality=not s['continuity_incomplete'] and not src['fallback'] and not src['missing'] and s['gaps_over_2s']==0
  start=ns(day); paths=[archive_inventory().get(pd.Timestamp(h,unit='ns',tz='UTC').strftime('%Y%m%d%H')) for h in range(start-3600*NS,start+DAY+3600*NS,3600*NS)]
  present=sum(p is not None and p.is_file() and 'orderbooks_slice' not in p.parts for p in paths)
  records.append({'day':day,'native_full_day_valid_at_original_scan':quality,'native_raw_hours_present':present,'native_raw_hours_required':len(paths),'eligible_forecasts':counts.get(day,0),'prior_day_trade_count':scans.get(previous,{}).get('trade_count')})
 inv=pd.DataFrame(records);inv.to_csv(OUT/'coverage_inventory.csv',index=False)
 c=[]
 for i in range(len(inv)-2):
  block=inv.iloc[i:i+3];days=block.day.tolist()
  if pd.Timestamp(days[-1])>=pd.Timestamp('2026-06-30'):continue
  if (pd.Timestamp(days[-1])-pd.Timestamp(days[0])).days!=2:continue
  if len({fold(x) for x in days})!=1:continue
  if block.native_full_day_valid_at_original_scan.all() and (block.eligible_forecasts>=2700).all() and block.prior_day_trade_count.notna().all():c.append({'start':days[0],'end_inclusive':days[-1],'prior_activity':float(block.prior_day_trade_count.mean()),'days':days})
 c.sort(key=lambda x:(x['prior_activity'],x['start']));chosen=[]
 for quant in [.1,.5,.9]:
  target=np.quantile([x['prior_activity'] for x in c],quant)
  avail=[x for x in c if all(abs((pd.Timestamp(x['start'])-pd.Timestamp(z['start'])).days)>=14 for z in chosen)]
  z=min(avail,key=lambda x:(abs(x['prior_activity']-target),x['start'])).copy();z.update(activity_quantile=quant,target_prior_trade_count=float(target));chosen.append(z)
 manifest={'selection_rule':'three non-overlapping 3-day periods nearest 10th, 50th, 90th percentiles of mean previous-day Gate trade count; >=14 days between starts; native full-day sequence quality and >=2700 matched forecast timestamps each day; within a development fold; end before 2026-06-30; chosen before outcomes. These are prospective candidates and require the native source files.','inventory_days':len(inv),'native_full_valid_days_at_original_scan':int(inv.native_full_day_valid_at_original_scan.sum()),'days_with_complete_native_sources_now':int((inv.native_raw_hours_present==inv.native_raw_hours_required).sum()),'native_hours_currently_present':int(inv.native_raw_hours_present.sum()),'dates_with_forecasts':int((inv.eligible_forecasts>0).sum()),'valid_3_day_candidates_at_original_scan':len(c),'periods':chosen}
 (OUT/'periods.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest,indent=2),flush=True)
def replay():
 periods=json.loads((OUT/'periods.json').read_text())['periods'];compile_tools()
 for day in [d for p in periods for d in p['days']]:
  dest=OUT/f'{day}.parquet'
  f=fold(day);starts=ns(day);end=starts+DAY
  missing=[pd.Timestamp(h,unit='ns',tz='UTC').isoformat() for h in range(starts-3600*NS,end+3600*NS,3600*NS) if (archive_inventory().get(pd.Timestamp(h,unit='ns',tz='UTC').strftime('%Y%m%d%H')) is None or not archive_inventory()[pd.Timestamp(h,unit='ns',tz='UTC').strftime('%Y%m%d%H')].is_file())]
  metadata=OUT/f'{day}.json'
  if dest.exists() and metadata.exists():
   old=json.loads(metadata.read_text());prior=set(old.get('missing_hours',[]))
   if prior==set(missing):print('reuse',day,flush=True);continue
   print('replay changed coverage',day,'previous_missing',len(prior),'current_missing',len(missing),flush=True)
  if missing:print('MISSING',day,len(missing),missing,flush=True)
  forecasts={};thresholds={}
  for m in MODELS:
   for s in SEEDS:
    z=pd.read_parquet(FORE/f'{f}_{s}_{m}_forecasts.parquet',columns=['t','p_target_fill']);z=z[(z.t>=starts//1000)&(z.t<end//1000)].copy();forecasts[(m,s)]=z
    thresholds[(m,s)]=json.loads((FORE/f'{f}_{s}_{m}_selection.json').read_text())['threshold']
  t=forecasts[('volatility',11)].t.to_numpy('int64');assert all(np.array_equal(v.t.to_numpy(),t) for v in forecasts.values())
  print('REPLAY',day,'origins',len(t),flush=True)
  with tempfile.TemporaryDirectory(dir=OUT) as tmp:
   ev,lev,feat,meta=prepare(day,Path(tmp),float('nan'),archive_end=ns('2026-07-01'))
   engine=Engine(ev,lev,1,ns('2026-07-01'))
   try:r=engine.run(t*1000,.0005,0)
   finally:engine.close()
   qty=r['qty'];pnl=r['pnl']/10;native_entry=np.where(np.isfinite(qty)&(qty>0),1000/qty,np.nan);native_exit=np.where(np.isfinite(pnl)&np.isfinite(qty)&(qty>0),(pnl+1000*1.0005)/.9995/qty,np.nan)
   data={'t':t,'native_status':[STATUS[k] for k in r['status']],'native_pnl':pnl,'native_entry_vwap':native_entry,'native_exit_vwap':native_exit}
   for m in MODELS:
    for s in SEEDS:data[f'{m}_{s}']=forecasts[(m,s)].p_target_fill.to_numpy()>=thresholds[(m,s)]
   pd.DataFrame(data).to_parquet(dest,index=False)
   (OUT/f'{day}.json').write_text(json.dumps({'day':day,'missing_hours':missing,'source_quality':meta,'forecast_origins':len(t),'native_status_counts':pd.Series(data['native_status']).value_counts().to_dict()},indent=2)+'\n')
   print('COMMIT',day,'native statuses',pd.Series(data['native_status']).value_counts().to_dict(),'quality',meta['quality_batch_counts'],flush=True)
 print('phase=native_replay_complete',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('stage',choices=['inventory','replay']);a=p.parse_args();OUT.mkdir(parents=True,exist_ok=True);inventory() if a.stage=='inventory' else replay()
