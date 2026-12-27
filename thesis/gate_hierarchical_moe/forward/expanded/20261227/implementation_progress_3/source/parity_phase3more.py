"""Bounded one-origin parity for additional Phase 3A/3B programs."""
import hashlib,json,os,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));from phase2 import Models as P2;from phase3more import Models as P3;from frozen import Frozen
A=EX/'gate_hierarchical_moe_phase3a_20261221T222741Z';B=EX/'gate_hierarchical_moe_phase3b_20261222T220651Z';F=EX/'gate_hierarchical_moe_phase4a_20261224T143203Z';SOURCE=EX/'gate_hierarchical_moe_phase2_20261221T095433Z/data/development_features.npz';STOP=1767225600000
AARMS=('E1','E2','E3','E4','K','U');BARMS=('Ff','Sf','Af','Nf','Fj','Sj','U')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def readj(p):return json.loads(p.read_text())
def call(b,p,cut):return 0 if b<cut else (1 if p>=.55 else -1 if p<=.45 else 0)
def main():
 ref=Frozen(EX.parent);p2=P2();model=P3(ref);cfg={x:readj(x/'CONFIG_FROZEN.json')['artifact_sha256'] for x in (A,B)};design=readj(F/'DESIGN_FROZEN.json')
 if sha(SOURCE)!='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff':raise ValueError('original feature source')
 with np.load(SOURCE,allow_pickle=False) as z:base={k:z[k] for k in ('timestamp','log_v','T','Z','J','R','I','D')}
 if np.any(base['timestamp']>=STOP):raise ValueError('reserved clock')
 records=[]
 for seed in (42,43,44):
  saved={}
  for source,arms in ((A,AARMS),(B,BARMS)):
   rel=f'data/fold3_seed{seed}_E.npz';path=source/rel
   if sha(path)!=cfg[source][rel]:raise ValueError('forecast commitment')
   with np.load(path,allow_pickle=False) as z:saved[source]={'t':z['timestamp'],'b':z['B'],**{a:z['p_'+a] for a in arms}}
  t=saved[A]['t'];b=saved[A]['b']
  if np.any(t>=STOP) or not np.array_equal(t,saved[B]['t']) or not np.array_equal(b,saved[B]['b']):raise ValueError('clock')
  cut=ref.head[seed][-1];preds=[saved[s][a] for s,arms in ((A,AARMS),(B,BARMS)) for a in arms];idx=np.unique(np.r_[np.linspace(0,len(t)-1,96,dtype=int),*[np.argsort(abs(v-boundary))[:5] for v in preds for boundary in (.45,.55)],np.argsort(abs(b-cut))[:10]]);wanted=t[idx];feats=[]
  for month in range(1,13):
   key=f'2025-{month:02d}';path=F/'features'/f'{key}.npz'
   if sha(path)!=design['feature_months'][key]:raise ValueError('feature binding')
   with np.load(path,allow_pickle=False) as z:ts=z['selected_timestamp'];x=z['X_fold3']
   selected=wanted[(wanted>=ts[0])&(wanted<=ts[-1])];pos=np.searchsorted(ts,selected)
   if np.any(pos>=len(ts)) or not np.array_equal(ts[pos],selected):raise ValueError('feature join')
   feats.extend(x[i] for i in pos)
  if len(feats)!=len(idx):raise ValueError('feature count')
  pos=np.searchsorted(base['timestamp'],wanted)
  if np.any(pos>=len(base['timestamp'])) or not np.array_equal(base['timestamp'][pos],wanted):raise ValueError('base clock')
  error=eb=0.;mismatch=0
  for j,x in enumerate(feats):
   f={k:float(v[pos[j]]) for k,v in base.items() if k!='timestamp'};row={'X0':x,'original':f};two=p2.predict(row,seed);bb,cut,h,reference=ref.predict(f,seed);pa,pb=model.predict(row,seed,reference,h,two);i=idx[j];eb=max(eb,abs(bb-float(b[i])))
   for source,arms,actual in ((A,AARMS,pa),(B,BARMS,pb)):
    for arm in arms:
     v=float(saved[source][arm][i]);error=max(error,abs(actual[arm]-v));mismatch+=int(call(bb,actual[arm],cut)!=call(float(b[i]),v,cut))
  if error>1e-12 or eb>1e-6 or mismatch:raise ValueError(f'Phase 3 extra parity seed={seed} error={error} breakout={eb} mismatch={mismatch}')
  records.append({'seed':seed,'origins':len(idx),'max_abs_probability_error':error,'max_abs_breakout_error':eb,'call_mismatches':mismatch});print(json.dumps({'stage':'phase3_extra_parity',**records[-1]}),flush=True)
 result={'status':'pass_sampled_extra_3a_3b_parity','cells':records,'adapter_sha256':sha(HERE/'phase3more.py'),'scope':'Bounded 2025 inputs, extra 3A/3B policies, threshold-near predictions and exact decisions.','limitations':['Live inputs, full account replay, historical full-clock equality and prospective execution remain unverified.']};p=ROOT/'receipts/PARTIAL_PHASE3MORE_PARITY.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
