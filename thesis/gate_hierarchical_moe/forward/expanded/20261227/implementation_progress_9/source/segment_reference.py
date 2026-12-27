"""Bounded historical account segments for the six original reference policies."""
import hashlib,json,os,sys,zipfile
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));from account import Account
C=EX/'gate_hierarchical_moe_phase3c_20261223T181655Z';A=EX/'gate_hierarchical_moe_phase3a_20261221T222741Z';B=EX/'gate_hierarchical_moe_phase3b_20261222T220651Z';GRID=EX.parent/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat';BASE=1625097600000;START=1735689600000;STOP=1767225600000;SPAN=7200000;TOL=2e-10
def readj(p):return json.loads(p.read_text())
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()
def encoded(v):return json.dumps(v,allow_nan=False,sort_keys=True,separators=(',',':')).encode()
def main():
 archive=C/'phase3c_diagnostics_review_small.zip';design=C/'DESIGN_FROZEN.json';check=readj(C/'ARCHIVE_VERIFIED.json')
 if check.get('status')!='pass' or check.get('sha256')!='9f5aa9d195c698f1a672f71b8df71893946d40b602450b6ddb2bf402eb051eae' or sha(archive)!=check['sha256'] or sha(design)!='b2714c707a548b5a6a6294fb09db682a156453f278fc513ea1c0773b7ce3a1a8':raise ValueError('Phase 3C acceptance binding')
 with zipfile.ZipFile(archive) as z:
  if z.read('DESIGN_FROZEN.json')!=design.read_bytes():raise ValueError('archive design mismatch')
 frozen=readj(design);cells=[];grid_fd=os.open(GRID,os.O_RDONLY)
 try:
  for seed in (42,43,44):
   cell=frozen['cells'][f'fold3_seed{seed}'];cut=float(cell['native'])
   for parent,short,arms in ((A,'a',('F','A','N','S')),(B,'b',('Aj','Nj'))):
    for arm in arms:
     folder=parent/'runs'/f'fold3_seed{seed}'/arm;commit=readj(folder/'COMMIT.json');complete_path=folder/'COMPLETE.json';trace=folder/'decision_trace.npz';complete=readj(complete_path)
     spec={'config_sha256':sha(parent/'CONFIG_FROZEN.json'),'key':[3,seed,arm],'stream_sha256':cell['streams'][short],'pilot':False,'lo':START,'hi':STOP,'guard_end':STOP,'cutoff':cut};fingerprint=hashlib.sha256(encoded(spec)).hexdigest()
     if commit['input_hash']!=fingerprint or complete['frozen_sha256']!=fingerprint or not complete['complete'] or complete['pilot'] or sha(complete_path)!=commit['account_sha256']:raise ValueError('reference account provenance')
     with np.load(trace,allow_pickle=False) as z:
      t=z['timestamp']
      if len(t)!=522725 or np.any(t<START) or np.any(t>=STOP) or np.any(np.diff(t)<=0):raise ValueError('invalid or reserved reference clock')
      b=z['B'];p=z['direction'];positions=z['position'];equity=z['equity'];scheduled=z['scheduled'];available=z['flat_opportunity'];orders=z['order']
     if sha(trace)!=complete['trace_sha256']:raise ValueError('reference trace binding')
     candidates=np.flatnonzero(orders & available & (t+SPAN<STOP));i=int(candidates[0]) if len(candidates) else 0
     if not available[i] or positions[i]!=0 or not np.isfinite(equity[i]) or equity[i]<=0:raise ValueError('segment must start flat')
     begin=int(t[i]);end=begin+SPAN;offset=((begin-BASE)//100)*8;length=(SPAN//100+1)*8
     if begin<START or end>=STOP or offset<0 or offset+length>((STOP-BASE)//100)*8:raise ValueError('segment outside pre-2026 bound')
     data=os.pread(grid_fd,length,offset)
     if len(data)!=length:raise ValueError('short bounded grid read')
     grid=np.frombuffer(data,dtype='<f8');acct=Account(float(equity[i]));checks=0;worst=0.;signals=entries=exits=0;j=i
     for k,price in enumerate(grid):
      ts=begin+100*k;decision=j<len(t) and int(t[j])==ts;call=(0 if not scheduled[j] or b[j]<cut else 1 if p[j]>=.55 else -1 if p[j]<=.45 else 0) if decision else None;mid=None if not np.isfinite(price) or price<=0 else float(price);events=acct.step(ts,mid,call)
      signals+=sum(x['event']=='signal' for x in events);entries+=sum(x['event']=='entry' for x in events);exits+=sum(x['event']=='exit' for x in events)
      if decision:
       view=acct.snapshot(mid);err=abs(float(view['equity'])-float(equity[j])) if view['equity'] is not None else float('inf');worst=max(worst,err)
       if int(view['position'])!=int(positions[j]) or any(x['event']=='signal' for x in events)!=bool(orders[j]) or err>TOL:raise ValueError(f'reference account segment mismatch seed={seed} arm={arm} timestamp={ts} equity={err}')
       checks+=1;j+=1
     cells.append({'seed':seed,'arm':arm,'start_utc_ms':begin,'duration_ms':SPAN,'decisions':checks,'signals':signals,'entries':entries,'exits':exits,'max_abs_equity':worst,'order_mismatches':0,'position_mismatches':0})
   print(json.dumps({'stage':'reference_account_segments','seed':seed,'cells':len(cells)}),flush=True)
 finally:os.close(grid_fd)
 result={'status':'pass_reference_historical_account_segments','cells':cells,'scope':'For each seed and reference arm, independently replay a bounded two-hour 2025 segment from its first eligible order, using authenticated archived signals.','limitations':['Signals are archived; current adapter prediction parity is checked separately.','These segments do not certify every historical state or a live deployment.']};out=ROOT/'receipts/PARTIAL_REFERENCE_SEGMENTS.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':result['status'],'cells':len(cells),'total_entries':sum(r['entries'] for r in cells)}),flush=True)
if __name__=='__main__':main()
