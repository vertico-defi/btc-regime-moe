"""Verify historical eligible clocks and sampled endpoint features without labels."""
import hashlib,io,json,os
from pathlib import Path
import numpy as np,pandas as pd
from scipy.special import expit,logit
from inputs_f_reference import Prefix
from signals import endpoint_features
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';E=ROOT/'experiments/gate_hierarchical_moe_phase1e_20261219T191902Z';F=ROOT/'experiments/gate_hierarchical_moe_phase1f_20261220T173246Z'
BASE=1625097600000;STOP=1767225600000;STEP=60000;N=(STOP-BASE)//STEP
EXPECTED={'features.csv':'9e0c21e07731e04d7cce35d684557920f71a6e4dc5c4609434004449d639580d','phase0_corrected.csv':'8e98702db26f364985e5d0ac5999c1dd8ee40a229e95f95a7df61834184670d4'}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def read_prefix(name,columns):
 with (A/'data'/name).open('rb',buffering=0) as f:
  bounded=Prefix(f,N+1)
  with io.BufferedReader(bounded,buffer_size=262144) as b:df=pd.read_csv(b,usecols=['decision_utc_ms',*columns])
  assert bounded.sha.hexdigest()==EXPECTED[name] and bounded.left==0
 t=df.pop('decision_utc_ms').to_numpy();assert t.dtype==np.int64 and len(t)==N and t[0]==BASE and t[-1]==STOP-STEP and np.all(np.diff(t)==STEP)
 return df

def main():
 prov=F/'review/provenance.json';cfg=json.loads((F/'CONFIG_FROZEN.json').read_text());assert sha(prov)==cfg['provenance_sha'];source=json.loads(prov.read_text())['sources']
 def pinned(p):
  key=p.relative_to(ROOT).as_posix();actual=sha(p);assert source[key]==actual,key;return actual
 v=read_prefix('features.csv',['trend','z','log_vol']);d=read_prefix('phase0_corrected.csv',['eligible_at_t']);assert d.eligible_at_t.isin([0,1]).all()
 raw=v[['log_vol','trend','z']].to_numpy(dtype=np.float64);eligible=d.eligible_at_t.to_numpy(bool)&np.isfinite(raw).all(axis=1)
 grid=np.memmap(ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64',shape=((STOP-BASE)//100,));prepared=json.loads((E/'data/preparation_checks.json').read_text());result=[]
 for fold in (1,2,3):
  lo=int(pd.Timestamp(f'{2022+fold}-01-01',tz='UTC').timestamp()*1000);hi=int(pd.Timestamp(f'{2023+fold}-01-01',tz='UTC').timestamp()*1000);i=(lo-BASE)//STEP;j=(hi-BASE)//STEP;idx=np.flatnonzero(eligible[i:j])+i;t=BASE+idx*STEP;assert len(t)==[516535,506530,522725][fold-1]
  # Select deterministic spread, independent of labels, probabilities and outcomes.
  sample=idx[np.linspace(0,len(idx)-1,1024,dtype=np.int64)];slots=sample[:,None]*600-np.arange(30,-1,-1,dtype=np.int64)[None,:]*600;assert slots.min()>=0 and slots.max()<len(grid);prices=np.asarray(grid[slots]);assert np.isfinite(prices).all() and (prices>0).all();calc=endpoint_features(np.log(prices));rebuilt=np.column_stack((np.log(calc['v']),calc['T'],calc['Z']));err=np.max(np.abs(rebuilt-raw[sample]),axis=0);assert np.all(err<1e-10),err
  for seed in (42,43,44):
   bp=E/f'data/fold{fold}_seed{seed}_breakout.npz';orig=A/f'runs/phase1/fold{fold}_seed{seed}/predictions_e.npz';trp=A/f'runs/phase1/fold{fold}_seed{seed}/transforms.json';hashes=[pinned(x) for x in (bp,orig,trp)];transform=json.loads(trp.read_text());cut=float(transform['training_hit_prevalence']);check=[x for x in prepared['checks'] if x['fold']==fold and x['seed']==seed];assert len(check)==1 and cut==check[0]['B_min']
   with np.load(bp,allow_pickle=False) as b,np.load(orig,allow_pickle=False) as old:
    assert np.array_equal(b['timestamp'],t) and np.array_equal(old['timestamp'],t);r=b['raw'];c=b['calibrated'];assert r.dtype==np.float32 and c.dtype==np.float32 and np.isfinite(r).all() and np.isfinite(c).all() and ((0<=r)&(r<=1)&(0<=c)&(c<=1)).all();prev=np.max(np.abs(r-old['b'].reshape(-1)));assert prev<=1e-7 and abs(float(prev)-check[0]['baseline_E_max_abs'])<1e-12 and np.array_equal(r.astype(np.float64)>=cut,old['b'].reshape(-1).astype(np.float64)>=cut);cal=transform['breakout_calibration'];assert cal['slope']>0;reconstructed=expit(cal['slope']*logit(np.clip(r,1e-12,1-1e-12))+cal['intercept']);errcal=float(np.max(np.abs(c.astype(float)-reconstructed.astype(float))));assert errcal<=2*np.finfo(c.dtype).eps and np.array_equal(c.astype(np.float64)>=cut,reconstructed.astype(np.float64)>=cut)
   result.append({'fold':fold,'seed':seed,'eligible_origins':len(t),'sampled_features':len(sample),'feature_max_abs':err.tolist(),'breakout_hashes':hashes,'B_min':cut,'raw_error':float(prev),'calibration_error':errcal})
   print('CLOCK_VERIFIED',fold,seed,len(t),flush=True)
 out={'status':'pass','label_columns_accessed':False,'grid_stop_exclusive_ms':STOP,'records':result};tmp=P/'review/clock_verification.tmp';tmp.write_text(json.dumps(out,indent=2)+'\n');os.replace(tmp,P/'review/clock_verification.json')
if __name__=='__main__':main()
