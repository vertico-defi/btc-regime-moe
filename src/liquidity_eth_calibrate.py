"""Training-fold-only five-basis-point depth and fixed-notional book walks."""
import json,os
from pathlib import Path
import numpy as np,pandas as pd
from liquidity_eth_books import band_depth,walk_bps
ROOT=Path('runs/liquidity_eth');FOLDS=['2025-07-01','2025-10-01','2026-01-01','2026-04-01'];STEP=30_000_000

def load(month):
 z=np.load(ROOT/(month+'.npz'));d=pd.read_parquet('runs/study/prepared/'+month+'.parquet',columns=['t','gvalid','ovalid']);ix=d.set_index('t').reindex(z['t']);return z,ix

def main():
 files=sorted(ROOT.glob('20??-??.npz'));assert len(files)==21, f'expected 21 cached months, got {len(files)}';sizes={};train_bands={fold:{v:{s:[] for s in ('bid','ask')} for v in ('gate','okx')} for fold in FOLDS};coverage={fold:{v:{s:[0,0] for s in ('bid','ask')} for v in ('gate','okx')} for fold in FOLDS}
 for f in files:
  z,valid=load(f.stem);t=z['t'];
  for v in ('gate','okx'):
   good=valid['gvalid' if v=='gate' else 'ovalid'].fillna(False).to_numpy(bool)
   for s in ('bid','ask'):
    px=z[f'{v}_{s}_px'];qty=z[f'{v}_{s}_qty'];depth,covered=band_depth(px,qty,s)
    for fold in FOLDS:
     inner=pd.Timestamp(fold,tz='UTC')-pd.Timedelta(days=30);cut=inner.value//1000;sel=good&(t+2*STEP<cut);covered_sel=sel&covered&np.isfinite(depth)&(depth>0);coverage[fold][v][s][0]+=int(covered_sel.sum());coverage[fold][v][s][1]+=int(sel.sum());train_bands[fold][v][s].append(depth[sel&np.isfinite(depth)&(depth>0)])
  z.close();print('phase=calibration_accumulate',f.stem,flush=True)
 for fold in FOLDS:
  sizes[fold]={}
  for v in ('gate','okx'):
   med={s:float(np.median(np.concatenate(train_bands[fold][v][s]))) for s in ('bid','ask')};sizes[fold][v]={'median_depth_usdt':med,'order_size_usdt':sum(med.values())/2,'band_coverage':{s:{'covered':coverage[fold][v][s][0],'valid_training_books':coverage[fold][v][s][1]} for s in ('bid','ask')}}
 (ROOT/'fold-calibration-top20.json').write_text(json.dumps(sizes,indent=2)+'\n');print('phase=calibration_frozen',json.dumps(sizes),flush=True)
 for fold in FOLDS:
  out=ROOT/'folds_top20'/fold;out.mkdir(parents=True,exist_ok=True)
  for f in files:
   dst=out/(f.stem+'.parquet')
   if dst.exists():continue
   z,valid=load(f.stem);data={'t':z['t']}
   for v in ('gate','okx'):
    for s in ('bid','ask'):
     px=z[f'{v}_{s}_px'];q=z[f'{v}_{s}_qty'];cost=walk_bps(px,q,sizes[fold][v]['order_size_usdt'],s);ok=valid['gvalid' if v=='gate' else 'ovalid'].fillna(False).to_numpy(bool);cost[~ok]=np.nan;data[f'{v}_{s}_cost_bps']=cost.astype('float32');data[f'{v}_{s}_insufficient']=ok&~np.isfinite(cost)
   temp=dst.with_suffix('.tmp');pd.DataFrame(data).to_parquet(temp,index=False);temp.replace(dst);z.close();print('phase=book_walk fold='+fold+' month='+f.stem,flush=True)
 print('phase=book_walk_complete',flush=True)
if __name__=='__main__':main()
