"""Threshold-targeted 2025 checks of every crossed 4B/5A gate."""
import hashlib,json,os,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE))
from expanded4a import Models as Expanded
from crossed import Models as Crossed
from frozen import Frozen
A=EX/'gate_hierarchical_moe_phase4a_20261224T143203Z';B=EX/'gate_hierarchical_moe_phase4b_20261225T084552Z';H=EX/'gate_hierarchical_moe_phase5a_20261225T152253Z';START=1735689600000;STOP=1767225600000
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()
def readj(p):return json.loads(p.read_text())
def call(b,p):return 0 if b<.2 else (1 if p>=.55 else -1 if p<=.45 else 0)
def main():
 design=A/'DESIGN_FROZEN.json';transform=EX/'gate_hierarchical_moe/runs/phase1/fold3_seed42/transforms.json'
 if sha(design)!='4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37' or sha(transform)!='26301197e63d40bee25025f2ff5f834ac23a988b935d976ff522b81de38505a2':raise ValueError('feature identity')
 d=readj(design);tr=readj(transform);expanded=Expanded();models=Crossed(expanded);ref=Frozen(EX.parent);records=[];needed=set()
 for e in (42,43,44):
  parent=A/'forecasts'/f'fold3_seed{e}';commit=readj(parent/'COMMIT.json');path=parent/'E.npz'
  with np.load(path,allow_pickle=False) as z:
   at=z['timestamp']
   if len(at)!=522725 or np.any(at<START) or np.any(at>=STOP) or np.any(np.diff(at)<=0):raise ValueError('4A forecast clock')
   baseB=z['B'];base={(c,a):(z[f'p_{c}_{a}'],z[f'w_{c}_{a}']) for c in ('X1','X2') for a in ('A','N')}
  if sha(path)!=commit['E_sha256']:raise ValueError('4A forecast commitment')
  for gate in (42,43,44):
   for phase,condition in (('4B','X1'),('4B','X2'),('5A','X1'),('5A','X1H')):
    for arm in ('A','N'):
     inherited=(phase=='4B' and gate==e) or (phase=='5A' and condition=='X1');source_phase=('4A' if gate==e else '4B') if inherited else phase
     if source_phase=='4A':tt=at;bb=baseB;p,w=base[(condition,arm)]
     else:
      folder=(B if source_phase=='4B' else H)/'forecasts'/f'fold3_e{e}_g{gate}_{condition}_{arm}_p20';c=readj(folder/'COMMIT.json');path=folder/'forecast.npz'
      with np.load(path,allow_pickle=False) as z:
       tt=z['timestamp']
       if len(tt)!=len(at) or np.any(tt<START) or np.any(tt>=STOP) or not np.array_equal(tt,at):raise ValueError('crossed forecast clock')
       bb=z['B'];p=z['p'];w=z['weights']
      if c.get('status')!='pass' or sha(path)!=c['forecast_sha256']:raise ValueError('crossed forecast binding')
     if not np.array_equal(bb,baseB) or p.shape!=(len(at),) or w.shape!=(len(at),4):raise ValueError('crossed forecast schema')
     idx=np.unique(np.r_[np.argsort(abs(p-.45))[:10],np.argsort(abs(p-.55))[:10],np.argsort(abs(bb-.2))[:10]])
     item={'e':e,'g':gate,'phase':phase,'condition':condition,'arm':arm,'timestamps':tt[idx].copy(),'p':p[idx].copy(),'weights':w[idx].copy(),'B':bb[idx].copy()};records.append(item);needed.update(map(int,item['timestamps']))
 if len(records)!=72:raise ValueError('crossed target inventory')
 hp=H/'hmm/fold3/filtered.npz';hm=readj(hp.parent/'FILTERED.json')
 with np.load(hp,allow_pickle=False) as z:
  ht=z['timestamp']
  if np.any(ht>=STOP) or np.any(np.diff(ht)<=0):raise ValueError('HMM clock')
  hq=z['q']
 if sha(hp)!=hm['arrays_sha256']:raise ValueError('HMM commitment')
 selected={};needed_sorted=np.asarray(sorted(needed),dtype=np.int64)
 for month in range(1,13):
  key=f'2025-{month:02d}';path=A/'features'/f'{key}.npz'
  with np.load(path,allow_pickle=False) as z:
   tt=z['selected_timestamp']
   if not len(tt) or np.any(tt<START) or np.any(tt>=STOP) or np.any(np.diff(tt)<=0):raise ValueError('feature clock')
   X=z['X_fold3'];U=z['U'];L=z['L']
  if sha(path)!=d['feature_months'][key]:raise ValueError('feature commitment')
  subset=needed_sorted[(needed_sorted>=tt[0])&(needed_sorted<=tt[-1])];loc=np.searchsorted(tt,subset);hpos=np.searchsorted(ht,subset)
  if np.any(loc>=len(tt)) or np.any(hpos>=len(ht)) or not np.array_equal(tt[loc],subset) or not np.array_equal(ht[hpos],subset):raise ValueError('target clock join')
  for j,ts in enumerate(subset):
   x=X[loc[j]];f={'T':float(x[0]),'Z':float(x[1]),'J':float(x[2]),'R':float(x[3]),'log_v':float(x[4]*tr['std'][0]+tr['mean'][0]),'I':int(x[7]),'D':int(x[8])};selected[int(ts)]=({'X0':x,'price_extra':U[loc[j]],'L1':L[loc[j]]},hq[hpos[j]],f)
 if set(selected)!=needed:raise ValueError('missing targeted features')
 cache={};checks=[]
 for item in records:
  errp=errw=errb=0.;mismatch=0
  for j,ts in enumerate(item['timestamps']):
   k=(item['e'],int(ts))
   if k not in cache:
    row,q,f=selected[int(ts)];cache[k]=(models.predict(row,q,item['e']),ref.predict(f,item['e'])[0])
   outputs,b=cache[k];out=outputs[(item['phase'],item['condition'],item['arm'],item['g'])];p=float(item['p'][j]);saved_b=float(item['B'][j]);errp=max(errp,abs(out['p']-p));errw=max(errw,float(np.max(abs(np.asarray(out['weights'])-item['weights'][j]))));errb=max(errb,abs(b-saved_b));mismatch+=int(call(b,out['p'])!=call(saved_b,p))
  if errp>1e-12 or errw>1e-12 or errb>1e-6 or mismatch:raise ValueError('crossed threshold mismatch '+str((item['e'],item['g'],item['phase'],item['condition'],item['arm'],errp,errw,errb,mismatch)))
  checks.append({k:item[k] for k in ('e','g','phase','condition','arm')}|{'origins':len(item['timestamps']),'max_abs_p':errp,'max_abs_weight':errw,'max_abs_breakout':errb,'call_mismatches':mismatch})
 result={'status':'pass_sampled_crossed_threshold_parity','cells':checks,'unique_origins':len(needed),'adapter_sha256':sha(HERE/'crossed.py'),'scope':'All 72 crossed labels, sampled nearest the p20 breakout and 0.45/0.55 directional thresholds using authenticated 2025 feature and state arrays.','limitations':['Feature construction and historical account segments are checked separately; this is not live enrollment evidence.']};out=ROOT/'receipts/PARTIAL_CROSSED_TARGETS.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':result['status'],'cells':len(checks),'unique_origins':len(needed),'max_abs_breakout':max(x['max_abs_breakout'] for x in checks)}),flush=True)
if __name__=='__main__':main()
