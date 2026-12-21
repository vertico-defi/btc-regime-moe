"""Build causal local feature table from bounded historical midpoint endpoints.

This preparatory step reads no label columns and does not fit or score models.
The resulting per-origin arrays stay local; they are not compact review outputs.
"""
import hashlib,json,os,time
from pathlib import Path
import numpy as np,pandas as pd
from signals import endpoint_features
from verify_clocks import A,BASE,STOP,STEP,read_prefix
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1]

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()

def main():
 verified=json.loads((P/'review/input_verification.json').read_text());assert verified['status']=='pass' and verified['grid_2026_bytes_read'] is False
 f=read_prefix('features.csv',['trend','z','log_vol']);d=read_prefix('phase0_corrected.csv',['eligible_at_t']);assert d.eligible_at_t.isin([0,1]).all()
 raw=f[['log_vol','trend','z']].to_numpy(dtype=np.float64);eligible=d.eligible_at_t.to_numpy(bool)&np.isfinite(raw).all(axis=1);start=int(pd.Timestamp('2022-01-01',tz='UTC').timestamp()*1000);idx=np.flatnonzero(eligible & ((BASE+np.arange(len(raw),dtype=np.int64)*STEP)>=start));n=len(idx);assert n>0
 grid=np.memmap(ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64',shape=((STOP-BASE)//100,));timestamps=BASE+idx*STEP;out={name:np.empty(n,dtype=np.float64) for name in ('log_v','T','Z','Zprev','J','R')};out['I']=np.empty(n,dtype=np.bool_);out['D']=np.empty(n,dtype=np.bool_);maxerr=np.zeros(3);begin=time.monotonic()
 for startrow in range(0,n,8192):
  sl=slice(startrow,min(n,startrow+8192));ii=idx[sl];slots=ii[:,None]*600-np.arange(30,-1,-1,dtype=np.int64)[None,:]*600;assert slots.min()>=0 and slots.max()<len(grid);prices=np.asarray(grid[slots]);assert np.isfinite(prices).all() and (prices>0).all();z=endpoint_features(np.log(prices));new=np.column_stack((np.log(z['v']),z['T'],z['Z']));old=raw[ii];maxerr=np.maximum(maxerr,np.max(np.abs(new-old),axis=0));assert np.allclose(new,old,rtol=0,atol=1e-10);assert np.array_equal(np.sign(new[:,1]),np.sign(old[:,1])) and np.array_equal(np.sign(new[:,2]),np.sign(old[:,2]));out['log_v'][sl]=new[:,0]
  for key in ('T','Z','Zprev','J','R','I','D'):out[key][sl]=z[key]
  if startrow%(8192*32)==0:print('FEATURES',startrow,'/',n,'elapsed',round(time.monotonic()-begin,1),flush=True)
 out['timestamp']=timestamps;data=P/'data';data.mkdir(exist_ok=True);target=data/'development_features.npz';tmp=data/'development_features.tmp.npz';np.savez(tmp,**out);os.replace(tmp,target)
 for fold in (1,2,3):
  lo=int(pd.Timestamp(f'{2022+fold}-01-01',tz='UTC').timestamp()*1000);hi=int(pd.Timestamp(f'{2023+fold}-01-01',tz='UTC').timestamp()*1000);assert int(((timestamps>=lo)&(timestamps<hi)).sum())==[516535,506530,522725][fold-1]
 summary={'status':'pass','rows':n,'first_ms':int(timestamps[0]),'last_ms':int(timestamps[-1]),'old_feature_max_abs':maxerr.tolist(),'sha256':sha(target),'label_columns_accessed':False,'grid_end_exclusive_ms':STOP,'elapsed_seconds':time.monotonic()-begin};(P/'review/feature_preparation.json').write_text(json.dumps(summary,indent=2)+'\n');print('FEATURES_COMPLETE',json.dumps(summary),flush=True)
if __name__=='__main__':main()
