"""Reconstruct pre-2026 features from bounded historical midpoint slices and quotes."""
import hashlib,json,os,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE))
from features import original
from features4a import price_features,book_features
from signals6a import signals
A=EX/'gate_hierarchical_moe_phase4a_20261224T143203Z';B=EX/'gate_hierarchical_moe_phase5b_20261226T110718Z';GRID=EX.parent/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat';TBASE=1625097600000;CUTOFF=1767225600000

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def readj(p):return json.loads(p.read_text())
def month_projection(key):
 p=A/'l1_projection'/f'{key}.json';r=readj(A/'l1_projection'/f'{key}.receipt.json');audit=readj(A/'l1_projection'/f'{key}.audit.json')
 if r['status']!='pass_month' or audit['status']!='pass_additional_sample' or sha(p)!=r['projection_sha256']:raise ValueError('unverified projection '+key)
 rows=readj(p)
 if not rows or rows[-1]['utc_ms']>=CUTOFF:raise ValueError('unbounded projection')
 return rows

def main():
 if sha(A/'DESIGN_FROZEN.json')!='4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37':raise ValueError('Phase 4A design mismatch')
 design=readj(A/'DESIGN_FROZEN.json');transform=EX/'gate_hierarchical_moe/runs/phase1/fold3_seed42/transforms.json'
 if sha(transform)!='26301197e63d40bee25025f2ff5f834ac23a988b935d976ff522b81de38505a2':raise ValueError('context transform binding')
 tr=readj(transform);mean=np.asarray(tr['mean']);std=np.asarray(tr['std']);count=0;worst={'X0':0.,'price':0.,'L1':0.,'signal':0.};timestamps=[]
 prev=month_projection('2024-12')
 for month in range(1,13):
  key=f'2025-{month:02d}';rows=month_projection(key);joined=prev[-30:]+rows;prev=rows;qt=np.asarray([r['utc_ms'] for r in joined],dtype=np.int64);src=A/'features'/f'{key}.npz';out=B/'features'/f'{key}.npz';rec=readj(B/'receipts/features'/f'{key}.json')
  if sha(src)!=design['feature_months'][key] or rec['source_sha256']!=sha(src) or sha(out)!=rec['output_sha256'] or rec['status']!='verified':raise ValueError('feature chain '+key)
  with np.load(src,allow_pickle=False) as z:t=z['selected_timestamp'];u=z['U'];l=z['L'];X=z['X_fold3']
  with np.load(out,allow_pickle=False) as z:st=z['timestamp'];saved=z['signal_fold3']
  if not np.array_equal(t,st) or np.any(t>=CUTOFF):raise ValueError('feature timestamp bounds')
  positions=np.unique(np.linspace(0,len(t)-1,8,dtype=int))
  for idx in positions:
   stamp=int(t[idx]);q=int(np.searchsorted(qt,stamp))
   if q<1 or q>=len(qt) or qt[q]!=stamp or qt[q-1]!=stamp-60000:raise ValueError('previous-minute quote unavailable')
   rb=joined[q]['row'];pb=joined[q-1]['row']
   if not rb or not pb or not rb['valid'] or not pb['valid'] or rb['duplicate'] or pb['duplicate']:raise ValueError('invalid historical book')
   offset=((stamp-TBASE)//100-18000)*8;n=18001*8;end=((CUTOFF-TBASE)//100)*8
   if offset<0 or offset+n>end:raise ValueError('reserved boundary')
   with GRID.open('rb',buffering=0) as f:f.seek(offset);data=f.read(n)
   if len(data)!=n:raise ValueError('incomplete midpoint window')
   grid=np.frombuffer(data,dtype='<f8')
   if not np.isfinite(grid).all() or np.any(grid<=0):raise ValueError('invalid midpoint window')
   prices=grid[::600];f=original(prices);ctx=(np.asarray([f['log_v'],abs(f['T']),abs(f['Z'])])-mean)/np.maximum(std,1e-8);h=np.r_[ctx,f['I'],f['D']];x=np.r_[f['T'],f['Z'],f['J'],f['R'],h];uu=price_features(np.log(prices));ll=book_features(rb['book'],pb['book']);ss=signals(x[None,:],uu[None,:],ll[None,:])[0]
   for name,v,reference in [('X0',x,X[idx]),('price',uu,u[idx]),('L1',ll,l[idx]),('signal',ss,saved[idx])]:worst[name]=max(worst[name],float(np.max(abs(v-reference))))
   count+=1;timestamps.append(stamp)
  print(json.dumps({'stage':'bounded_feature_parity','month':key,'origins':count,'max_abs':worst}),flush=True)
 if count<96 or max(worst.values())>1e-10:raise ValueError('historical feature parity '+str(worst))
 result={'status':'pass_bounded_historical_feature_samples','origins':count,'max_abs':worst,'tolerance':1e-10,'years':[2025],'midpoint_access':'unbuffered bounded 18001-slot slices only','adapter_sha256':sha(HERE/'features.py'),'limitations':['Sampled formula and alignment check only; not a public-feed pilot or complete policy parity.']};p=ROOT/'receipts/PARTIAL_FEATURE_PARITY_V2.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
