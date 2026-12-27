"""Bounded Phase 1E scalar adapter check against its saved 2025 direction clock."""
import hashlib,json,os,sys,zipfile
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));from regime1e import Models
E=EX/'gate_hierarchical_moe_phase1e_20261219T191902Z';STOP=1767225600000;START=1735689600000

def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()

def main():
 path=E/'data/fold3_direction.npz';expected={'timestamp.npy','T.npy','Z.npy','vol.npy','D.npy','low.npy','raw.npy','calibrated.npy'}
 with zipfile.ZipFile(path) as z:
  if set(z.namelist())!=expected:raise ValueError('unexpected 1E direction archive layout')
 with np.load(path,allow_pickle=False) as z:
  t=z['timestamp']
  if len(t)!=522725 or np.any(t<START) or np.any(t>=STOP) or np.any(np.diff(t)<=0):raise ValueError('invalid or reserved 1E clock')
  T=z['T'];Z=z['Z'];vol=z['vol'];direction=z['D'];low=z['low'];raw=z['raw'];cal=z['calibrated']
  if any(len(x)!=len(t) for x in (T,Z,vol,direction,low,raw,cal)) or raw.shape!=(len(t),5) or cal.shape!=(len(t),5):raise ValueError('direction schema')
 model=Models();ix=set(map(int,np.linspace(0,len(t)-1,96,dtype=int)))
 for arr in (T,Z,vol-model.median):ix.update(map(int,np.argsort(abs(arr))[:10]))
 for k in range(5):
  for boundary in (.45,.55):
   ix.update(map(int,np.argsort(abs(raw[:,k]-boundary))[:10]));ix.update(map(int,np.argsort(abs(cal[:,k]-boundary))[:10]))
 max_raw=max_cal=0.;mismatch=0;names=('P0','P1','P2','Q','QD')
 for i in sorted(ix):
  r,c=model.predict({'T':float(T[i]),'Z':float(Z[i]),'vol':float(vol[i])})
  if bool(direction[i])!=(T[i]*Z[i]>0) or bool(low[i])!=(vol[i]<=model.median):raise ValueError('1E mask mismatch')
  for j,name in enumerate(names):
   max_raw=max(max_raw,abs(r[name]-float(raw[i,j])));max_cal=max(max_cal,abs(c[name]-float(cal[i,j])))
   for value,reference in ((r[name],raw[i,j]),(c[name],cal[i,j])):
    mismatch+=int((1 if value>=.55 else -1 if value<=.45 else 0)!=(1 if reference>=.55 else -1 if reference<=.45 else 0))
 if max_raw>1e-12 or max_cal>1e-12 or mismatch:raise ValueError(f'1E direction parity {max_raw} {max_cal} {mismatch}')
 value={'status':'pass_sampled_1e_direction_only','origins':len(ix),'clock_rows':len(t),'max_abs_raw':max_raw,'max_abs_calibrated':max_cal,'direction_call_mismatches':mismatch,'adapter_sha256':sha(HERE/'regime1e.py'),'source_sha256_after_clock_check':sha(path),'limitations':['The local direction array has no independently authenticated file hash in the compact archive. This is corroborating evidence, not authenticated production enrollment.','Breakout screens, account paths and cross-phase alias lineage need independent checks.']};out=ROOT/'receipts/PARTIAL_1E_DIRECTION_PARITY.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(value,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({k:v for k,v in value.items() if k!='limitations'}),flush=True)
if __name__=='__main__':main()
