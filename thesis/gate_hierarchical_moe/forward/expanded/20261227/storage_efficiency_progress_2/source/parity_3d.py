"""Bounded full-clock Phase 3D screen checks against saved annual calls."""
import hashlib,json,os,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));from entry3d import Models;from frozen import Frozen
A=EX/'gate_hierarchical_moe_phase3a_20261221T222741Z';D=EX/'gate_hierarchical_moe_phase3d_20261224T081945Z';STOP=1767225600000

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def readj(p):return json.loads(p.read_text())
def main():
 models=Models();reference=Frozen(EX.parent);cfg=readj(A/'CONFIG_FROZEN.json')['artifact_sha256'];records=[]
 for seed in (42,43,44):
  rel=f'data/fold3_seed{seed}_E.npz';source=A/rel
  if sha(source)!=cfg[rel]:raise ValueError('Phase 3A forecast commitment')
  with np.load(source,allow_pickle=False) as z:t=z['timestamp'];b=z['B'];ps={arm:z['p_'+arm] for arm in ('F','A','N')}
  if len(t)!=522725 or np.any(t>=STOP) or np.any(np.diff(t)<=0):raise ValueError('invalid bounded clock')
  native=reference.head[seed][-1];m=models.models[seed];active=np.asarray(m['active'],bool);scale=np.asarray(m['scale']);beta=np.asarray(m['beta']);mu=np.asarray(m['mean'])
  for arm in ('F','A','N'):
   p=ps[arm];side=(p>=.55).astype(np.int8)-(p<=.45).astype(np.int8);margin=2*np.where(side>0,p,1-p)-1;X=np.column_stack((b,margin,b*margin));z=(X-mu)/np.where(active,scale,1)*active;value=m['alpha']+np.sum(z*beta,axis=1);cut=m['cutoff']
   for rule in ('value','matched'):
    path=D/'cells'/f'fold3_seed{seed}'/'accounts'/f'{arm}@{rule}.npz';receipt=readj(path.with_name(path.name+'.receipt.json'))
    if sha(path)!=receipt['sha256']:raise ValueError('Phase 3D account commitment')
    with np.load(path,allow_pickle=False) as v:calls=v['calls'];scheduled=v['scheduled']
    extra=value>0 if rule=='value' else (np.zeros(len(t),dtype=bool) if cut is None else b>=cut);expected=np.where(scheduled&(b>=native)&extra,side,0).astype(np.int8)
    if not np.array_equal(calls,expected):raise ValueError('full-clock 3D call mismatch '+str((seed,arm,rule,int(np.count_nonzero(calls!=expected)))))
    targets=np.unique(np.r_[np.linspace(0,len(t)-1,96,dtype=int),np.argsort(abs(value))[:10],np.argsort(abs(b-native))[:10],np.argsort(abs(b-(cut if cut is not None else native)))[:10],np.argsort(abs(p-.45))[:10],np.argsort(abs(p-.55))[:10]])
    mismatch=0
    for i in targets:
     v=models.screen(seed,float(b[i]),float(p[i]),native)[rule]['call'];v=v if scheduled[i] else 0;mismatch+=int(v!=calls[i])
    if mismatch:raise ValueError('one-origin 3D call mismatch')
    records.append({'seed':seed,'arm':arm,'rule':rule,'full_clock_origins':len(t),'sampled_origins':len(targets),'mismatches':0})
  print(json.dumps({'stage':'3d_screen_parity','seed':seed,'verified_keys':len(records)}),flush=True)
 if len(records)!=18:raise ValueError('screen count')
 result={'status':'pass_full_clock_3d_screen_parity','keys':len(records),'records':records,'adapter_sha256':sha(HERE/'entry3d.py'),'scope':'Bounded 2025 archived probabilities; full-clock and one-origin 3D value and matched screen calls.','limitations':['Live inputs, full account replay and prospective execution remain unverified.']};p=ROOT/'receipts/PARTIAL_3D_PARITY.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':result['status'],'keys':len(records),'full_clock_origins_per_key':len(t)}),flush=True)
if __name__=='__main__':main()
