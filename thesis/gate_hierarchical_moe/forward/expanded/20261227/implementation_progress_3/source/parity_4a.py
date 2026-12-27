"""One-origin frozen Phase 4A policy parity on bounded development features."""
import hashlib,json,os,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE))
from expanded4a import Models
from frozen import Frozen
A=EX/'gate_hierarchical_moe_phase4a_20261224T143203Z';SOURCE=EX/'gate_hierarchical_moe_phase2_20261221T095433Z/data/development_features.npz';STOP=1767225600000

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def readj(p):return json.loads(p.read_text())
def call(b,p,cut):return 0 if b<cut else (1 if p>=.55 else -1 if p<=.45 else 0)
def main():
 models=Models();reference=Frozen(EX.parent)
 if sha(SOURCE)!='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff':raise ValueError('original feature source')
 with np.load(SOURCE,allow_pickle=False) as z:base={k:z[k] for k in ('timestamp','log_v','T','Z','J','R','I','D')}
 if np.any(base['timestamp']>=STOP) or np.any(np.diff(base['timestamp'])<=0):raise ValueError('reserved feature boundary')
 records=[]
 for seed in (42,43,44):
  folder=A/'forecasts'/f'fold3_seed{seed}';marker=readj(folder/'COMMIT.json');path=folder/'E.npz'
  if marker.get('status')!='pass' or sha(path)!=marker['E_sha256']:raise ValueError('4A forecast commitment')
  with np.load(path,allow_pickle=False) as z:
   t=z['timestamp'];b=z['B'];saved={(x,a):z[f'p_{x}_{a}'] for x in ('X0','X1','X2','X3') for a in ('F','A','N') if (x,a)!=('X2','F')};saved[('X2','F')]=saved[('X1','F')];weights={(x,a):z[f'w_{x}_{a}'] for x in ('X0','X1','X2','X3') for a in ('A','N')}
  if len(t)!=522725 or np.any(t>=STOP) or np.any(np.diff(t)<=0):raise ValueError('4A clock')
  indexes=np.unique(np.r_[np.linspace(0,len(t)-1,96,dtype=int),*[np.argsort(abs(v-boundary))[:4] for v in saved.values() for boundary in (.45,.55)],np.argsort(abs(b-.2))[:10]])
  wanted=t[indexes];feat=[]
  for month in range(1,13):
   key=f'2025-{month:02d}';file=A/'features'/f'{key}.npz'
   if sha(file)!=marker['spec']['feature_months'][key]:raise ValueError('feature commitment '+key)
   with np.load(file,allow_pickle=False) as z:ts=z['selected_timestamp'];x=z['X_fold3'];u=z['U'];l=z['L']
   chosen=wanted[(wanted>=ts[0])&(wanted<=ts[-1])];ix=np.searchsorted(ts,chosen)
   if np.any(ix>=len(ts)) or not np.array_equal(ts[ix],chosen):raise ValueError('feature join')
   feat.extend((int(ts[i]),x[i],u[i],l[i]) for i in ix)
  if len(feat)!=len(indexes) or not np.array_equal(np.asarray([x[0] for x in feat]),wanted):raise ValueError('sample count')
  bp=np.searchsorted(base['timestamp'],wanted)
  if np.any(bp>=len(base['timestamp'])) or not np.array_equal(base['timestamp'][bp],wanted):raise ValueError('original feature join')
  errs={'probability':0.,'weights':0.,'breakout':0.};mismatches=0
  for j,(ts,x,u,l) in enumerate(feat):
   src={k:float(v[bp[j]]) for k,v in base.items() if k!='timestamp'};bb,cut,h,ref=reference.predict(src,seed);out=models.predict({'X0':x,'price_extra':u,'L1':l},seed,ref);i=indexes[j];errs['breakout']=max(errs['breakout'],abs(bb-float(b[i])))
   for key,item in out.items():
    p=float(item['p']);refp=float(saved[key][i]);errs['probability']=max(errs['probability'],abs(p-refp))
    if key[1]!='F':errs['weights']=max(errs['weights'],float(np.max(abs(np.asarray(item['weights'])-weights[key][i]))))
    for threshold in (cut,.2):mismatches+=int(call(bb,p,threshold)!=call(float(b[i]),refp,threshold))
  if errs['probability']>1e-12 or errs['weights']>1e-12 or errs['breakout']>1e-6 or mismatches:raise ValueError('Phase 4A parity failure '+str((seed,errs,mismatches)))
  records.append({'seed':seed,'origins':len(indexes),'max_abs':errs,'call_mismatches':mismatches});print(json.dumps({'stage':'4a_sampled_parity',**records[-1]}),flush=True)
 result={'status':'pass_sampled_4a_forecast_parity','cells':records,'adapter_sha256':sha(HERE/'expanded4a.py'),'scope':'Bounded 2025 archived input features; sampled and threshold-near predictions and exact decisions for all 4A model/screen combinations.','limitations':['Live feature inputs, full account replay, crossed-seed gates and prospective execution remain unverified.']};p=ROOT/'receipts/PARTIAL_4A_PARITY.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
