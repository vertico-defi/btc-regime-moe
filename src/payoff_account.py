"""One-position native account check for frozen payoff signals on selected days."""
import json,tempfile
from pathlib import Path
import numpy as np,pandas as pd
from payoff_train import FOLDS
from native_signal_compare import OUT,FORE,Engine,STATUS,compile_tools,prepare,ns

def main():
 root=Path('runs/payoff');periods=json.loads((OUT/'periods.json').read_text())['periods'];compile_tools();results=[]
 for period in periods:
  parts=[]
  for day in period['days']:
   original=pd.read_parquet(OUT/f'{day}.parquet',columns=['t','native_status','native_pnl']);cache=root/f'native_exit_{day}.parquet'
   if cache.exists():x=pd.read_parquet(cache)
   else:
    print('account replay',day,flush=True)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
     ev,lev,feat,meta=prepare(day,Path(tmp),float('nan'),archive_end=ns('2026-07-01'));engine=Engine(ev,lev,1,ns('2026-07-01'))
     try:r=engine.run(original.t.to_numpy('int64')*1000,.0005,0)
     finally:engine.close()
     assert np.array_equal(np.array([STATUS[i] for i in r['status']]),original.native_status.to_numpy());np.testing.assert_allclose(r['pnl']/10,original.native_pnl.to_numpy(),rtol=0,atol=1e-10,equal_nan=True);ix=r['exit'];ex=np.full(len(ix),-1,dtype='int64');v=ix>=0;ex[v]=ev['t'][ix[v]];x=pd.DataFrame({'t':original.t,'exit_ns':ex});x.to_parquet(cache,index=False)
   assert np.array_equal(x.t,original.t);original=original.merge(x,on='t',validate='one_to_one');parts.append(original)
  df=pd.concat(parts).sort_values('t');start=max(k for k,_ in FOLDS if k<=period['start'])
  for model in ['linear','nonlinear','moe']:
   for seed in [11,23,37]:
    p=pd.read_parquet(root/f'{start}_{seed}_{model}_forecasts.parquet');d=df.merge(p,on='t',validate='one_to_one');busy=-1;signals=0;entries=0;pnl=0.;unknown=0
    for row in d.itertuples(index=False):
     if row.predicted_pnl<=0:continue
     signals+=1;decision=row.t*1000
     if decision<=busy:continue
     entries+=1
     if row.exit_ns<0:unknown+=1;busy=decision+1805*10**9
     else:pnl+=row.native_pnl;busy=row.exit_ns
    results.append({'period':period['start'],'model':model,'seed':seed,'signals':signals,'entries':entries,'unknown':unknown,'known_pnl_usdt':pnl,'mean_pnl_per_entry':pnl/(entries-unknown) if entries>unknown else None})
 Path('reports/payoff-native-account.json').write_text(json.dumps({'rule':'one hypothetical 1000 USDT account, first signal strictly after prior exit; unknown reserves 1805 seconds; resets only between separated periods','results':results},indent=2)+'\n');print('phase=account_complete',flush=True)
if __name__=='__main__':main()
