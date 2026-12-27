"""Bounded one-origin Phase 1E/1F direction and calibration checks."""
import csv,hashlib,io,json,os,sys
from pathlib import Path
import numpy as np
import torch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));from regime1e import Models,member;from frozen import Frozen;from features import original
F=EX/'gate_hierarchical_moe_phase1f_20261220T173246Z';E=EX/'gate_hierarchical_moe_phase1e_20261219T191902Z';GRID=EX.parent/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat';BASE=1625097600000;STOP=1767225600000;CONFIG='3591a425e92a05192b0cdbf680ece17ae3db4f2a12bdf6d61035a55e87b13f7f'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def readj(p):return json.loads(p.read_text())
def call(b,p,cut):return 0 if b<cut else (1 if p>=.55 else -1 if p<=.45 else 0)
def main():
 if sha(F/'CONFIG_FROZEN.json')!=CONFIG:raise ValueError('1F config')
 archive=F/'phase1f_calibration_review_small.zip';text=member(archive,'e0d751c822956757339ef8852282f0ca7daa625fc0edd1b544c938ddb2ff56ff','review/original_reconciliation.csv').decode();reconciled=list(csv.DictReader(io.StringIO(text)));model=Models();ref=Frozen(EX.parent);rows=[];cache={}
 for seed in (42,43,44):
  for mode in ('00','11'):
   for arm in ('P2','Q','QD'):
    folder=E/'runs'/f'fold3_seed{seed}'/f'{"raw" if mode=="00" else "calibrated"}_{arm}';path=folder/'decision_trace.npz';matching=[r for r in reconciled if r['fold']=='3' and r['seed']==str(seed) and r['cell']==mode and r['arm']==arm and r['status']=='pass']
    if len(matching)!=1 or int(matching[0]['decisions'])!=522725:raise ValueError('missing 1F original-path reconciliation')
    with np.load(path,allow_pickle=False) as z:t=z['timestamp'];b=z['B'];p=z['direction']
    if len(t)!=522725 or np.any(t>=STOP) or np.any(np.diff(t)<=0):raise ValueError('reserved or invalid clock')
    cutoff=ref.head[seed][-1];ix=np.unique(np.r_[np.linspace(0,len(t)-1,96,dtype=int),np.argsort(abs(p-.45))[:10],np.argsort(abs(p-.55))[:10],np.argsort(abs(b-cutoff))[:10]]);errp=errb=0.;mismatch=0
    for i in ix:
     ts=int(t[i])
     if ts not in cache:
      off=((ts-BASE)//100-18000)*8;n=18001*8
      if off<0 or off+n>((STOP-BASE)//100)*8:raise ValueError('reserved bound')
      with GRID.open('rb',buffering=0) as f:f.seek(off);data=f.read(n)
      a=np.frombuffer(data,dtype='<f8')
      if len(a)!=18001 or not np.isfinite(a).all() or np.any(a<=0):raise ValueError('missing quote window')
      cache[ts]=original(a[::600])
     f=cache[ts];raw,cal=model.predict(f);direction=(cal if mode[1]=='1' else raw)[arm];bb,cut,_,_=ref.predict(f,seed)
     if mode[0]=='0':
      m,s,_,w,bias,_=ref.head[seed];v=np.asarray([f['log_v'],abs(f['T']),abs(f['Z'])]);x=torch.as_tensor((v-m)/s,dtype=torch.float32).reshape(1,3)
      with torch.no_grad():bb=float(torch.sigmoid(torch.nn.functional.linear(x,w,bias)).item())
     errp=max(errp,abs(direction-float(p[i])));errb=max(errb,abs(bb-float(b[i])));mismatch+=int(call(bb,direction,cut)!=call(float(b[i]),float(p[i]),cut))
    if errp>1e-12 or errb>1e-6 or mismatch:raise ValueError(f'1F parity {seed} {mode} {arm}: {errp} {errb} {mismatch}')
    rows.append({'seed':seed,'mode':mode,'arm':arm,'origins':len(ix),'max_abs_direction':errp,'max_abs_breakout':errb,'call_mismatches':mismatch})
  print(json.dumps({'stage':'1ef_parity','seed':seed,'keys':len(rows)}),flush=True)
 result={'status':'pass_sampled_1f_diagonal_parity','keys':len(rows),'cells':rows,'adapter_sha256':sha(HERE/'regime1e.py'),'scope':'Bounded 2025 Phase 1E raw and calibrated traces inherited by 1F 00 and 11; all three arms/seeds and threshold decisions.','limitations':['The local individual traces lack an authenticated individual file hash in the compact archive; the authenticated 1F original-path reconciliation confirms their prior aggregate checks, not their current individual bytes.','Cross-phase physical ledger alias lineage, live input and prospective execution remain unverified.']};p=ROOT/'receipts/PARTIAL_1EF_DIAGONAL_PARITY.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':result['status'],'keys':len(rows),'max_abs_direction':max(r['max_abs_direction'] for r in rows),'max_abs_breakout':max(r['max_abs_breakout'] for r in rows)}),flush=True)
if __name__=='__main__':main()
