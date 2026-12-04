"""Build strictly-before and strictly-after trade candidates with tie exclusion.

Use neighbouring monthly archives where present; stable timestamp ordering is not assumed.
"""
import argparse, json, calendar
from pathlib import Path
import numpy as np
import pandas as pd

def candidates(path,grid,best_t,best_p,best_id,ambiguous,direction):
 inversions=0; last=None; count=0
 for c in pd.read_csv(path,header=None,names=['t','id','p','q','s'],dtype={'t':'string','id':'int64','p':'float64'},chunksize=250000,compression='gzip'):
  x=c.t.str.split('.',n=1,expand=True); us=x[0].astype('int64').to_numpy()*1_000_000+x[1].fillna('').str.pad(6,side='right',fillchar='0').str[:6].replace('','0').astype('int64').to_numpy()
  inversions+=int((np.diff(us)<0).sum())+int(last is not None and len(us)>0 and us[0]<last); last=us[-1]; order=np.argsort(us,kind='stable'); us=us[order]; prices=c.p.to_numpy()[order]; ids=c.id.to_numpy()[order]
  side='right' if direction=='next' else 'left'; pos=np.searchsorted(us,grid,side=side)+(0 if direction=='next' else -1); valid=(pos>=0)&(pos<len(us)); ix=np.flatnonzero(valid); pos=pos[ix]; t=us[pos]
  lo=np.searchsorted(us,t,side='left'); hi=np.searchsorted(us,t,side='right'); tied=hi-lo>1
  # Equal timestamps are ambiguous only if their prices differ.
  tie_bad=np.zeros(len(ix),bool)
  for z in np.flatnonzero(tied): tie_bad[z]=np.any(prices[lo[z]:hi[z]]!=prices[pos[z]])
  better=(t<best_t[ix]) if direction=='next' else (t>best_t[ix]); same=t==best_t[ix]
  ambiguous[ix[same]] |= tie_bad[same] | (prices[pos[same]]!=best_p[ix[same]])
  use=ix[better]; bp=pos[better]; best_t[use]=us[bp]; best_p[use]=prices[bp]; best_id[use]=ids[bp]; ambiguous[use]=tie_bad[better]; count+=len(c)
 return count,inversions

def run(month,base,out):
 start=pd.Timestamp(month[:4]+'-'+month[4:]+'-01',tz='UTC'); stop=start+pd.offsets.MonthBegin(); grid=np.arange(start.value//1000,stop.value//1000,30_000_000,dtype='int64'); n=len(grid); result={'decision_us':grid}; stats={'month':month,'files':[]}
 for direction in ('previous','next'):
  t=np.full(n,np.iinfo('int64').max if direction=='next' else np.iinfo('int64').min,dtype='int64'); p=np.full(n,np.nan); ids=np.full(n,-1,dtype='int64'); amb=np.zeros(n,bool)
  # Current file plus immediate neighbour for cross-month candidates.
  periods=[start,start+(pd.offsets.MonthBegin() if direction=='next' else -pd.offsets.MonthBegin())]
  for dt in periods:
   m=dt.strftime('%Y%m'); f=base/m/f'BTC_USDT-{m}.csv.gz'
   if f.exists():
    count,inv=candidates(f,grid,t,p,ids,amb,direction); stats['files'].append({'month':m,'direction':direction,'trades':count,'timestamp_inversions':inv})
  found=np.isfinite(p); result[direction+'_us']=pd.array(np.where(found,t,0),dtype='Int64'); result[direction+'_id']=pd.array(np.where(found,ids,0),dtype='Int64'); result[direction+'_price']=p; result[direction+'_ambiguous']=amb; stats[direction+'_unresolved']=int((~found).sum()); stats[direction+'_ambiguous']=int(amb.sum())
 frame=pd.DataFrame(result)
 for side in ('previous','next'): frame.loc[frame[side+'_price'].isna(),[side+'_us',side+'_id']]=pd.NA
 tmp=out.with_suffix('.tmp'); frame.to_parquet(tmp,index=False); tmp.replace(out); return stats

def main():
 p=argparse.ArgumentParser(); p.add_argument('--root',default='..');p.add_argument('--output',default='runs/full/trades_v2');p.add_argument('--start',default='202410');p.add_argument('--end',default='202608');a=p.parse_args(); base=Path(a.root)/'data/gate/spot/BTC-USDT/source/spot/deals';out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
 for f in sorted(base.glob('20????/BTC_USDT-20????.csv.gz')):
  m=f.parent.name
  if not a.start<=m<=a.end:continue
  dest=out/(m+'.parquet'); report=out/(m+'.json')
  if dest.exists() and report.exists():print('reuse '+m,flush=True);continue
  print('trade validation '+m,flush=True); s=run(m,base,dest);report.write_text(json.dumps(s,indent=2));print(json.dumps(s),flush=True)
 print('trade validation complete',flush=True)
if __name__=='__main__':main()
