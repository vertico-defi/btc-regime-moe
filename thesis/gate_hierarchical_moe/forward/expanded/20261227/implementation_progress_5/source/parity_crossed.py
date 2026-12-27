"""Bounded sampled parity for all crossed 4B and 5A gate combinations."""
import hashlib,json,os,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));from expanded4a import Models as Expanded;from crossed import Models as Crossed
A=EX/'gate_hierarchical_moe_phase4a_20261224T143203Z';B=EX/'gate_hierarchical_moe_phase4b_20261225T084552Z';H=EX/'gate_hierarchical_moe_phase5a_20261225T152253Z';STOP=1767225600000

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def readj(p):return json.loads(p.read_text())
def main():
 expanded=Expanded();models=Crossed(expanded);hp=H/'hmm/fold3/filtered.npz';marker=readj(hp.parent/'FILTERED.json')
 if sha(hp)!=marker['arrays_sha256']:raise ValueError('HMM commitment')
 with np.load(hp,allow_pickle=False) as z:ht=z['timestamp'];hq=z['q']
 if np.any(ht>=STOP):raise ValueError('reserved HMM clock')
 samples=[]
 for month in range(1,13):
  key=f'2025-{month:02d}';path=A/'features'/f'{key}.npz';d=readj(A/'DESIGN_FROZEN.json')
  if sha(path)!=d['feature_months'][key]:raise ValueError('feature binding')
  with np.load(path,allow_pickle=False) as z:t=z['selected_timestamp'];x=z['X_fold3'];u=z['U'];l=z['L']
  ix=np.unique(np.linspace(0,len(t)-1,8,dtype=int));pos=np.searchsorted(ht,t[ix])
  if np.any(pos>=len(ht)) or not np.array_equal(ht[pos],t[ix]):raise ValueError('HMM clock join')
  samples.extend((int(t[i]),{'X0':x[i],'price_extra':u[i],'L1':l[i]},hq[pos[j]]) for j,i in enumerate(ix))
 if len(samples)!=96:raise ValueError('sample coverage')
 timestamps=np.asarray([s[0] for s in samples]);checks=[]
 for e in (42,43,44):
  predictions=[models.predict(row,q,e) for _,row,q in samples];parent=A/'forecasts'/f'fold3_seed{e}';commit=readj(parent/'COMMIT.json')
  if sha(parent/'E.npz')!=commit['E_sha256']:raise ValueError('4A forecast binding')
  with np.load(parent/'E.npz',allow_pickle=False) as z:at=z['timestamp'];baseB=z['B'];base={(c,a):(z[f'p_{c}_{a}'],z[f'w_{c}_{a}']) for c in ('X1','X2') for a in ('A','N')}
  ix=np.searchsorted(at,timestamps)
  if np.any(ix>=len(at)) or not np.array_equal(at[ix],timestamps):raise ValueError('4A clock join')
  for g in (42,43,44):
   for phase,condition in (('4B','X1'),('4B','X2'),('5A','X1'),('5A','X1H')):
    for arm in ('A','N'):
     if (phase=='4B' and g==e) or (phase=='5A' and condition=='X1'):
      source_phase='4A' if g==e else '4B';source_condition=condition
     else:source_phase=phase;source_condition=condition
     if source_phase=='4A':p,w=base[(condition,arm)];tt=at;bb=baseB
     else:
      root=B if source_phase=='4B' else H;key=f'fold3_e{e}_g{g}_{source_condition}_{arm}_p20';folder=root/'forecasts'/key;c=readj(folder/'COMMIT.json');path=folder/'forecast.npz'
      if c.get('status')!='pass' or sha(path)!=c['forecast_sha256']:raise ValueError('crossed forecast binding '+key)
      with np.load(path,allow_pickle=False) as z:tt=z['timestamp'];bb=z['B'];p=z['p'];w=z['weights']
     loc=np.searchsorted(tt,timestamps)
     if np.any(loc>=len(tt)) or not np.array_equal(tt[loc],timestamps) or not np.array_equal(bb[loc],baseB[ix]):raise ValueError('crossed source clock or breakout')
     dp=dw=0.;mismatch=0
     for j,index in enumerate(loc):
      out=predictions[j][(phase,condition,arm,g)];v=float(p[index]);dp=max(dp,abs(out['p']-v));dw=max(dw,float(np.max(abs(np.asarray(out['weights'])-w[index]))));actual=0 if bb[index]<.2 else (1 if out['p']>=.55 else -1 if out['p']<=.45 else 0);expected=0 if bb[index]<.2 else (1 if v>=.55 else -1 if v<=.45 else 0);mismatch+=int(actual!=expected)
     if dp>1e-12 or dw>1e-12 or mismatch:raise ValueError('crossed parity '+str((e,g,phase,condition,arm,dp,dw,mismatch)))
     checks.append({'bank_seed':e,'gate_seed':g,'phase':phase,'condition':condition,'arm':arm,'origins':len(loc),'max_abs_p':dp,'max_abs_weight':dw,'call_mismatches':mismatch})
  print(json.dumps({'stage':'crossed_parity','bank_seed':e,'verified_policy_keys':len(checks),'origins_each':96}),flush=True)
 if len(checks)!=72:raise ValueError('crossed inventory')
 result={'status':'pass_sampled_crossed_gate_parity','keys':len(checks),'cells':checks,'adapter_sha256':sha(HERE/'crossed.py'),'scope':'Bounded 2025 archived feature and causally verified historical HMM inputs; all 4B and 5A crossed combinations.','limitations':['Threshold-near targeted inputs, complete account replay, live input and prospective behavior remain unverified.']};p=ROOT/'receipts/PARTIAL_CROSSED_PARITY.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':result['status'],'keys':len(checks),'origins_each':96,'max_abs_p':max(x['max_abs_p'] for x in checks),'max_abs_weight':max(x['max_abs_weight'] for x in checks)}),flush=True)
if __name__=='__main__':main()
