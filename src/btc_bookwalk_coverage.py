"""Compute exact top-20 fill-depth coverage on the frozen 18-input evaluation origins."""
import json
from pathlib import Path
import numpy as np,pandas as pd
from btc_bookwalk_train import FOLDS,COSTS
ROOT=Path('runs/liquidity_eth');sizes=json.loads((ROOT/'fold-calibration-top20.json').read_text());result=[]
for fold,stop in FOLDS:
 f=pd.read_parquet(f'runs/neural_experts/{fold}_11_two_forecasts.parquet',columns=['t']);origins=f.t.to_numpy('int64');assert len(origins)==len(np.unique(origins));totals={f'{v}_{s}':np.zeros(3,dtype='int64') for v in ('gate','okx') for s in ('ask','bid')};common=0;seen=0;vary={k:[] for k in COSTS}
 for day in pd.date_range(pd.Timestamp(fold)-pd.DateOffset(months=1),stop,freq='MS',inclusive='left'):
  month=day.strftime('%Y-%m');z=np.load(ROOT/(month+'.npz'));ts=z['t'];idx=np.searchsorted(ts,origins);ok=idx<len(ts);safe=np.minimum(idx,len(ts)-1);ok &= ts[safe]==origins;ix=idx[ok];selected=origins[ok];seen+=len(ix);cost=pd.read_parquet(ROOT/'folds_top20'/fold/(month+'.parquet'));lookup=cost.set_index('t').reindex(selected);allgood=np.isfinite(lookup[COSTS].to_numpy(float)).all(1);common+=int(allgood.sum())
  for v in ('gate','okx'):
   for s in ('ask','bid'):
    px=z[f'{v}_{s}_px'][ix];qty=z[f'{v}_{s}_qty'][ix];target=sizes[fold][v]['order_size_usdt'];total=np.cumsum(px*qty,axis=1);one=total[:,0]>=target;many=(~one)&(total[:,-1]>=target);missing=~(one|many);valid=np.isfinite(lookup[f'{v}_{s}_cost_bps'].to_numpy());assert np.array_equal(~missing,valid);totals[f'{v}_{s}']+=np.array([one.sum(),many.sum(),missing.sum()]);vary[f'{v}_{s}_cost_bps'].append(lookup[f'{v}_{s}_cost_bps'].to_numpy()[allgood])
  z.close()
 assert seen==len(origins);entry={'fold':fold,'baseline_eligible_origins':seen,'all_four_available':common,'all_four_available_pct':100*common/seen,'side_counts':{k:{'level_1':int(v[0]),'levels_2_20':int(v[1]),'insufficient':int(v[2])} for k,v in totals.items()},'complete_feature_std_bps':{k:float(np.std(np.concatenate(v))) for k,v in vary.items()}};result.append(entry);print(json.dumps(entry),flush=True)
Path('reports/btc-bookwalk-coverage.json').write_text(json.dumps({'population':'existing 18-input eligible evaluation origins, once per date/time','folds':result},indent=2)+'\n')
