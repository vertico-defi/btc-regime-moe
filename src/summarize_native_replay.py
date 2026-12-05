"""Summarize paired native and sampled outcomes; individual forecasts stay local."""
import json
from pathlib import Path
import numpy as np,pandas as pd
from native_signal_compare import OUT,FORE,MODELS,SEEDS,KNOWN

def main():
 periods=json.loads((OUT/'periods.json').read_text())['periods'];sample=pd.read_parquet(FORE/'sampled_labels.parquet');sample['sampled_entry']=1000/sample.qty_btc;sample['sampled_exit']=(sample.pnl_usdt+1000*1.0005)/.9995/sample.qty_btc
 result={'scope':'Overlapping hypothetical entries; these are not sequential-account returns. Differences and decompositions use identical decisions resolved by both methods. Selector statistics pool the three seed-specific signal sets; seeds repeat origins.','periods':[]};all_dates=[]
 for period in periods:
  rows=[];missing=[];metas=[]
  for day in period['days']:
   p=OUT/f'{day}.parquet'
   if not p.exists():missing.append(day);continue
   m=json.loads((OUT/f'{day}.json').read_text());metas.append(m);d=pd.read_parquet(p);d['day']=day;rows.append(d)
  if missing:raise RuntimeError('unprocessed decision dates: '+str(missing))
  d=pd.concat(rows).merge(sample[['t','status','pnl_usdt','sampled_entry','sampled_exit']],on='t',how='left',validate='one_to_one');assert d.status.notna().all();paired=d.native_status.isin(KNOWN)&d.status.isin(KNOWN);z={'start':period['start'],'end':period['end_inclusive'],'days':period['days'],'eligible_decisions':len(d),'native_status_counts':{k:int(v) for k,v in d.native_status.value_counts().items()},'sampled_status_counts':{k:int(v) for k,v in d.status.value_counts().items()},'missing_source_hours':sorted({h for m in metas for h in m['missing_hours']}),'quality_by_day':[{'day':m['day'],'quality':m['source_quality']['quality_batch_counts'],'gaps':m['source_quality']['update_sequence_gaps']} for m in metas],'selectors':[]}; all_dates.extend(period['days'])
  for name in ['all',*MODELS]:
   frames=[]
   for s in ([None] if name=='all' else SEEDS):
    mask=np.ones(len(d),bool) if s is None else d[f'{name}_{s}'].to_numpy(bool);sel=d[mask].copy();sel['paired']=paired[mask];frames.append(sel)
   x=pd.concat(frames);q=x[x.paired];n=len(q);r={'name':name,'seed_repetitions':1 if name=='all' else 3,'signals_pooled':len(x),'paired_resolved':n,'native_unresolved':int((~x.native_status.isin(KNOWN)).sum()),'sampled_unresolved':int((~x.status.isin(KNOWN)).sum()),'outcome_changed':int((q.native_status!=q.status).sum()),'outcome_changed_fraction':float((q.native_status!=q.status).mean()) if n else None,'native_minus_sampled_pnl':float((q.native_pnl-q.pnl_usdt).mean()) if n else None,'native_minus_sampled_entry_vwap':float((q.native_entry_vwap-q.sampled_entry).mean()) if n else None,'native_minus_sampled_exit_vwap':float((q.native_exit_vwap-q.sampled_exit).mean()) if n else None,'transitions':pd.crosstab(q.native_status,q.status).to_dict(),'outcomes':{}}
   for typ,st,pnl in [('native','native_status','native_pnl'),('sampled','status','pnl_usdt')]:
    r['outcomes'][typ]={'mean_pnl':float(q[pnl].mean()) if n else None,'counts':{k:int((q[st]==k).sum()) for k in sorted(KNOWN)},'contribution_per_entry':{k:float(q.loc[q[st]==k,pnl].sum()/n) if n else None for k in sorted(KNOWN)}}
   z['selectors'].append(r)
  result['periods'].append(z)
 Path('reports/native-replay-comparison.json').write_text(json.dumps(result,indent=2)+'\n')
 lines=['# Native versus sampled no-stop opportunity replay','','Native and sampled P&L are paired on the same saved out-of-fold decisions resolved under both methods. Native uses sequence-validated full-book paths, 500 ms minimum order delay, 1,000 USDT walk, 5 bps on each side, one delayed target exit attempt and a 30-minute no-stop timeout. Sampled outcomes use 30-second books. All figures represent overlapping hypothetical entries, not an account return. Frozen thresholds and forecasts are unchanged. Selector counts pool the three seed-specific signal sets; the same decision can appear for multiple seeds.','', '| Period | Selector | Signals / seed | Matched / seed | Status changed | Native − sampled P&L | Native mean | Sampled mean |','|---|---|---:|---:|---:|---:|---:|---:|']
 for z in result['periods']:
  for r in z['selectors']:
   den=r['seed_repetitions'];f=lambda v:f'{v:+.3f}' if v is not None else 'unavailable';lines.append(f"| {z['start']}–{z['end']} | {r['name']} | {r['signals_pooled']/den:.1f} | {r['paired_resolved']/den:.1f} | {r['outcome_changed_fraction']:.1%} | {f(r['native_minus_sampled_pnl'])} | {f(r['outcomes']['native']['mean_pnl'])} | {f(r['outcomes']['sampled']['mean_pnl'])} |" if r['outcome_changed_fraction'] is not None else f"| {z['start']}–{z['end']} | {r['name']} | {r['signals_pooled']/den:.1f} | 0 | unavailable | unavailable | unavailable | unavailable |")
 lines+=['','## P&L decomposition','', 'Each contribution is the status-specific P&L sum divided by all paired resolved selected entries; contributions add to the mean.','','| Period | Selector | Source | Target fill | Slipped exit | Timeout |','|---|---|---|---:|---:|---:|']
 for z in result['periods']:
  for r in z['selectors']:
   for source in ['native','sampled']:
    c=r['outcomes'][source]['contribution_per_entry'];fmt=lambda v:f'{v:+.3f}' if v is not None else 'unavailable';lines.append(f"| {z['start']} | {r['name']} | {source} | {fmt(c['target_fill'])} | {fmt(c['target_slipped'])} | {fmt(c['expiry'])} |")
 lines+=['','The companion JSON records outcome transitions, unresolved counts and missing source hours. Mean VWAP differences compare potentially different fill times and are not estimates of exchange slippage. Restored source archives and per-decision ledgers are local.']
 Path('reports/native-replay-comparison.md').write_text('\n'.join(lines)+'\n');print('phase=native_aggregate_complete',flush=True)
if __name__=='__main__':main()
