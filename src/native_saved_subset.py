"""Compare previously saved sequential-account native outcomes to sampled labels.

This is not an all-origins replay. Forecasts, thresholds and native outcomes predate
this script. Raw per-decision joins stay under runs/ and only aggregates are exported.
"""
import json,sqlite3
from pathlib import Path
import numpy as np,pandas as pd
from native_signal_compare import ROOT,FORE,OUT,FOLDS,SEEDS,MODELS,KNOWN

def main():
 native=pd.read_parquet(FORE/'native_selected_matches.parquet');sample=pd.read_parquet(FORE/'sampled_labels.parquet');db=sqlite3.connect((ROOT/'studies/gate_archive_opportunities/work/full/study.sqlite').as_uri()+'?mode=ro',uri=True)
 rows=db.execute("select decision,details from account where scenario='primary' and side='long' and decision >= ? and decision < ? and decision%30000000000=0",(pd.Timestamp('2025-07-01',tz='UTC').value,pd.Timestamp('2026-07-01',tz='UTC').value)).fetchall();db.close();details=[]
 for t,j in rows:
  q=json.loads(j);details.append({'t':t//1000,'native_entry_vwap':q.get('entry_vwap'),'native_exit_vwap':q.get('exit_vwap')})
 d=native.merge(pd.DataFrame(details),on='t',validate='one_to_one').merge(sample,on='t',suffixes=('_native','_sampled'),validate='one_to_one');d['sampled_entry_vwap']=1000/d.qty_btc;d['sampled_exit_vwap']=(d.pnl_usdt_sampled+1000*1.0005)/.9995/d.qty_btc
 pieces=[]
 for fold in FOLDS:
  frames={}; thresholds={}
  for m in MODELS:
   for s in SEEDS:
    x=pd.read_parquet(FORE/f'{fold}_{s}_{m}_forecasts.parquet',columns=['t','p_target_fill']);frames[(m,s)]=x;thresholds[(m,s)]=json.loads((FORE/f'{fold}_{s}_{m}_selection.json').read_text())['threshold']
  b=d.merge(frames[('volatility',11)][['t']],on='t',validate='one_to_one');
  for (m,s),x in frames.items():
   z=b[['t']].merge(x,on='t',validate='one_to_one');b[f'{m}_{s}']=z.p_target_fill.to_numpy()>=thresholds[(m,s)]
  pieces.append(b)
 d=pd.concat(pieces,ignore_index=True);d.to_parquet(OUT/'saved_native_subset.parquet',index=False);known=d.status_native.isin(KNOWN)&d.status_sampled.isin(KNOWN);paired=d[known];ct=pd.crosstab(d.status_native,d.status_sampled)
 result={'warning':'Sequential one-account admissions, not all decision origins or independent overlapping entries; selected after previous account exit, sample too small and selective for ranking inference. Results are descriptive, seed rows repeat the same decisions.','matched_out_of_fold':len(d),'known_both':len(paired),'native_status':d.status_native.value_counts().to_dict(),'sampled_status':d.status_sampled.value_counts().to_dict(),'status_cross_tab':{str(i):{str(k):int(v) for k,v in row.items()} for i,row in ct.iterrows()},'entry_native_minus_sampled_usdt':float((paired.native_entry_vwap-paired.sampled_entry_vwap).mean()),'exit_native_minus_sampled_usdt':float((paired.native_exit_vwap-paired.sampled_exit_vwap).mean()),'pnl_native_minus_sampled_usdt':float((paired.pnl_usdt_native-paired.pnl_usdt_sampled).mean()),'selectors':[]}
 for m in MODELS:
  for s in SEEDS:
   z=paired[paired[f'{m}_{s}']];v={'model':m,'seed':s,'selected':len(z)}
   for kind in ['native','sampled']:
    stat=z[f'status_{kind}'];pnl=z[f'pnl_usdt_{kind}'];v[kind]={'mean_pnl':float(pnl.mean()) if len(z) else None,'counts':{k:int((stat==k).sum()) for k in sorted(KNOWN)},'contribution_usdt_per_selected':{k:float(pnl[stat==k].sum()/len(z)) if len(z) else None for k in sorted(KNOWN)}}
   result['selectors'].append(v)
 OUT.mkdir(parents=True,exist_ok=True);Path('reports/native-saved-subset.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
