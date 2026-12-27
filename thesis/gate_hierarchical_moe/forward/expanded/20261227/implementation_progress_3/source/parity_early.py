"""Bounded one-origin Phase 1 and 1B parity, retaining strict tolerances."""
import hashlib,json,os,sys,zipfile
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));from early_models import Models
A=EX/'gate_hierarchical_moe';B=EX/'gate_hierarchical_moe_phase1b_20261219';SOURCE=EX/'gate_hierarchical_moe_phase2_20261221T095433Z/data/development_features.npz';STOP=1767225600000

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def readj(p):return json.loads(p.read_text())
def call(b,p,cut):return 0 if b<cut else (1 if p>=.55 else -1 if p<=.45 else 0)
def main():
 model=Models();bind=readj(ROOT/'receipts/EARLY_MODEL_BINDINGS.json');az=A/'gate_hierarchical_moe_phase1_review.zip';bz=B/'phase1b_review.zip'
 if sha(az)!=bind['phase1_archive_sha256'] or sha(bz)!=bind['phase1b_archive_sha256'] or sha(SOURCE)!='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff':raise ValueError('early archive/source changed')
 with zipfile.ZipFile(az) as z:am={x['path']:x['sha256'] for x in json.loads(z.read('MANIFEST.json'))}
 with zipfile.ZipFile(bz) as z:bm={x['path']:x['sha256'] for x in json.loads(z.read('MANIFEST.json'))}
 with np.load(SOURCE,allow_pickle=False) as z:features={k:z[k] for k in ('timestamp','log_v','T','Z','J','R','I','D')}
 if np.any(features['timestamp']>=STOP):raise ValueError('reserved feature clock')
 rows=[]
 for seed in (42,43,44):
  rel=f'runs/phase1/fold3_seed{seed}/predictions_e.npz';p=A/rel
  if sha(p)!=am[rel]:raise ValueError('Phase 1 forecast binding')
  with np.load(p,allow_pickle=False) as z:t=z['timestamp'];braw=z['b'];bcal=z['calibrated_b'];pd=z['directions'];pc=z['calibrated_directions']
  if len(t)!=522725 or np.any(t>=STOP):raise ValueError('Phase 1 time bounds')
  streams={}
  for budget in (50,300):
   for gate in ('affine','nonlinear'):
    for second in ('real','neutral'):
     rel=f'runs/fold3_seed{seed}/budget{budget}/{gate}_{second}_forecast.npz';path=B/rel
     if sha(path)!=bm[rel]:raise ValueError('Phase 1B forecast binding')
     with np.load(path,allow_pickle=False) as z:ts=z['timestamp'];v=z['direction'];vc=z['calibrated_direction']
     if np.any(ts>=STOP) or np.any(np.diff(ts)<=0):raise ValueError('1B time boundary')
     pos=np.searchsorted(ts,t)
     if np.any(pos>=len(ts)) or not np.array_equal(ts[pos],t):raise ValueError('1B time join')
     streams[(budget,gate,second)]=(v[pos],vc[pos])
  targets=[pd[:,j] for j in range(7)]+[pc[:,j] for j in range(7)]+[v for pair in streams.values() for v in pair];cut=float(model.models[seed][0]['training_hit_prevalence']);idx=np.unique(np.r_[np.linspace(0,len(t)-1,96,dtype=int),*[np.argsort(abs(v-boundary))[:3] for v in targets for boundary in (.45,.55)],np.argsort(abs(braw-cut))[:10],np.argsort(abs(bcal-cut))[:10]]);pos=np.searchsorted(features['timestamp'],t[idx])
  if np.any(pos>=len(features['timestamp'])) or not np.array_equal(features['timestamp'][pos],t[idx]):raise ValueError('original feature join')
  maxp={'1':0.,'1B':0.};maxb=0.;mismatch={'1':0,'1B':0};names=('trend','reversion','fixed','constant','affine','neural','unrestricted')
  for j,i in enumerate(idx):
   f={k:float(v[pos[j]]) for k,v in features.items() if k!='timestamp'};out=model.predict(f,seed)
   for n,name in enumerate(names):
    for mode,sb,sp in (('raw',braw[i],pd[i,n]),('calibrated',bcal[i],pc[i,n])):
     actualb,actualp=out[('1',name,mode)];maxp['1']=max(maxp['1'],abs(actualp-float(sp)));maxb=max(maxb,abs(actualb-float(sb)));mismatch['1']+=int(call(actualb,actualp,cut)!=call(float(sb),float(sp),cut))
   for (budget,gate,second),pair in streams.items():
    for mode,sb,sp in (('raw',braw[i],pair[0][i]),('calibrated',bcal[i],pair[1][i])):
     actualb,actualp=out[('1B',f'{gate}.{second}.budget{budget}',mode)];maxp['1B']=max(maxp['1B'],abs(actualp-float(sp)));maxb=max(maxb,abs(actualb-float(sb)));mismatch['1B']+=int(call(actualb,actualp,cut)!=call(float(sb),float(sp),cut))
  print(json.dumps({'stage':'early_parity','seed':seed,'origins':len(idx),'max_abs_direction':maxp,'max_abs_breakout':maxb,'call_mismatches':mismatch}),flush=True)
  if max(maxp.values())>1e-12 or maxb>1e-6 or any(mismatch.values()):raise ValueError(f'early one-origin parity failed seed={seed}, direction={maxp}, breakout={maxb}, calls={mismatch}')
  rows.append({'seed':seed,'origins':len(idx),'max_abs_direction':maxp,'max_abs_breakout':maxb,'call_mismatches':mismatch})
 result={'status':'pass_sampled_early_model_parity','cells':rows,'adapter_sha256':sha(HERE/'early_models.py'),'scope':'Bounded 2025 archived Phase 1 and 1B probabilities; one-origin predictions and exact call checks.','limitations':['Live inputs, full account replay and prospective execution remain unverified.']};p=ROOT/'receipts/PARTIAL_EARLY_PARITY.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
