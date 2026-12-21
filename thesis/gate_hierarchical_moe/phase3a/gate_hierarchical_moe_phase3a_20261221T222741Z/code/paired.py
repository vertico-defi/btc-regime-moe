"""Offline paired Phase 3A UTC-day moving-block Sharpe inference.

Inputs are complete daily simple returns only; no quote or training access.
"""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
ARMS=('E1','E2','E3','E4','F','K','A','N','S','U');SEEDS=(42,43,44);YEARS=(2023,2024,2025);WIDTHS=(7,3,14)
CONTRASTS=('N-A','N-F','N-K','N-S','N-U','N-E1','N-E2','N-E3','N-E4','A-K','K-F')

def arrays(df):
 required=['day','fold','seed','arm','return','quote_start_valid','quote_end_valid'];d=df[required].copy()
 if d.isna().any().any() or set(d.arm)!=set(ARMS) or set(d.seed)!=set(SEEDS) or set(d.fold)!={1,2,3} or d.duplicated(['seed','arm','day']).any():raise ValueError('incomplete or duplicated daily account records')
 keys=pd.MultiIndex.from_product([SEEDS,ARMS],names=['seed','arm']);parts=[]
 for fold,year in enumerate(YEARS,1):
  block=d.loc[d.fold==fold];first=int(np.datetime64(f'{year}-01-01','D').astype(int));days=np.arange(first,first+(366 if year==2024 else 365))
  if len(block)!=len(days)*len(keys) or not np.array_equal(np.sort(block.day.unique()),days):raise ValueError('incomplete UTC dates')
  for flag in ('quote_start_valid','quote_end_valid'):
   if not block[flag].isin((True,False)).all() or block.groupby('day')[flag].nunique().max()!=1:raise ValueError('invalid common quote flag')
  f=block.drop_duplicates('day').sort_values('day')
  if not np.array_equal(f.quote_end_valid.to_numpy()[:-1],f.quote_start_valid.to_numpy()[1:]):raise ValueError('inconsistent boundary flags')
  r=block.pivot(index='day',columns=['seed','arm'],values='return').reindex(index=days,columns=keys).to_numpy(dtype=np.float64)
  if not np.isfinite(r).all() or (r<=-1).any():raise ValueError('nonfinite or insolvent return')
  parts.append(np.ascontiguousarray(r.reshape(len(days),len(SEEDS),len(ARMS))))
 return parts

def sharpe(r):
 r=np.asarray(r,dtype=np.float64);sd=np.std(r,axis=-3,ddof=1);mean=np.mean(r,axis=-3);usable=(sd>0)&(np.ptp(r,axis=-3)>0)
 return np.divide(np.sqrt(365)*mean,sd,out=np.full_like(mean,np.nan),where=usable)

def contrasts(s):
 s=np.asarray(s,dtype=np.float64)
 if s.shape[-2:]!=(len(SEEDS),len(ARMS)):raise ValueError('expected seed and arm axes')
 e1,e2,e3,e4,f,k,a,n,single,u=np.moveaxis(s,-1,0);base=[n-a,n-f,n-k,n-single,n-u,n-e1,n-e2,n-e3,n-e4,a-k,k-f]
 return np.stack(base,axis=-1)

def bootstrap(linked,lengths,width,batches=50):
 rng=np.random.default_rng(20261219);results=[]
 for _ in range(batches):
  pieces=[];offset=0
  for n in lengths:
   if n<width:raise ValueError('block longer than year')
   starts=rng.integers(0,n-width+1,size=(100,(n+width-1)//width));idx=(starts[:,:,None]+np.arange(width)).reshape(100,-1)[:,:n];pieces.append(offset+idx);offset+=n
  indices=np.concatenate(pieces,axis=1)
  for start in range(0,100,10):results.append(contrasts(sharpe(linked[indices[start:start+10]])).mean(axis=-2))
 return np.concatenate(results)

def compute(daily,outdir):
 years=arrays(daily);linked=np.concatenate(years);point=contrasts(sharpe(linked));detail=[]
 for label,values in [('linked',point),*((str(y),contrasts(sharpe(v))) for y,v in zip(YEARS,years))]:
  for j,name in enumerate(CONTRASTS):
   for i,seed in enumerate(SEEDS):detail.append({'period':label,'seed':seed,'contrast':name,'estimate':values[i,j]})
   detail.append({'period':label,'seed':'mean','contrast':name,'estimate':values[:,j].mean()})
 for n,year in enumerate(YEARS):
  v=contrasts(sharpe(np.concatenate([q for i,q in enumerate(years) if i!=n])))
  for j,name in enumerate(CONTRASTS):detail.append({'period':f'exclude_{year}','seed':'mean','contrast':name,'estimate':v[:,j].mean()})
 summary=[]
 for width in WIDTHS:
  draws=bootstrap(linked,list(map(len,years)),width)
  for j,name in enumerate(CONTRASTS):
   valid=draws[:,j][np.isfinite(draws[:,j])];lo,hi=np.quantile(valid,[.025,.975]) if len(valid) else (np.nan,np.nan)
   summary.append({'contrast':name,'block_days':width,'estimate':point[:,j].mean(),'lower':lo,'upper':hi,'valid_draws':len(valid),'undefined_draws':len(draws)-len(valid),'interval_condition':'conditional on defined replicates' if len(valid)<len(draws) else 'all replicates defined'})
 # Remove one day at a time; the main result always retains all dates.
 dates=np.concatenate([np.arange(int(np.datetime64(f'{y}-01-01','D').astype(int)),int(np.datetime64(f'{y+1}-01-01','D').astype(int))) for y in YEARS]);influence=[]
 for i,day in enumerate(dates):
  v=contrasts(sharpe(np.delete(linked,i,axis=0)))[:,0].mean();influence.append({'day':int(day),'N_minus_A_without_day':v})
 out=Path(outdir);out.mkdir(parents=True,exist_ok=True);summary=pd.DataFrame(summary);summary.to_csv(out/'paired.csv',index=False,float_format='%.17g');pd.DataFrame(detail).to_csv(out/'paired_seed_year.csv',index=False,float_format='%.17g');pd.DataFrame(influence).to_csv(out/'single_day_influence.csv',index=False,float_format='%.17g');return summary

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('daily',type=Path);p.add_argument('outdir',type=Path);a=p.parse_args();d=pd.read_csv(a.daily,float_precision='round_trip');print(compute(d,a.outdir).to_string(index=False))
if __name__=='__main__':main()
