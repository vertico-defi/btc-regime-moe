"""Bounded historical 6A account segments using archived calls, never live data."""
import hashlib,json,os,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));from account import Account
P6=EX/'gate_hierarchical_moe_phase6a_20261226T213001Z';GRID=EX.parent/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat';BASE=1625097600000;START=1735689600000;STOP=1767225600000;SPAN=7200000;TOL=2e-10
def readj(p):return json.loads(p.read_text())
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()
def main():
 folder=P6/'forecasts/fold3';mark=readj(folder/'COMMIT.json');source=folder/'arrays.npz'
 with np.load(source,allow_pickle=False) as z:t=z['timestamp']
 if len(t)!=522725 or np.any(t<START) or np.any(t>=STOP) or np.any(np.diff(t)<=0):raise ValueError('reserved or invalid forecast clock')
 if sha(source)!=mark['arrays_sha256'] or sha(folder/'binding.json')!=mark['binding_sha256']:raise ValueError('forecast commitment')
 rows=[];fd=os.open(GRID,os.O_RDONLY)
 try:
  for seed in (42,43,44):
   for policy in ('G','GC','H','S','P'):
    a=P6/'accounts'/f'fold3_e{seed}_{policy}_p20';commit=readj(a/'COMMIT.json');binding=readj(a/'binding.json');source=a/'arrays.npz'
    if binding['lo']!=START or binding['end']!=STOP or sha(source)!=commit['arrays_sha256'] or sha(a/'binding.json')!=commit['binding_sha256']:raise ValueError('account binding')
    with np.load(source,allow_pickle=False) as z:orders=z['orders'];available=z['available'];position=z['position'];equity=z['equity'];calls=z['calls'];trades=z['trades']
    candidates=np.flatnonzero(orders & available & (t+SPAN<STOP));i=int(candidates[0]) if len(candidates) else 0
    if not available[i] or position[i]!=0 or not np.isfinite(equity[i]) or equity[i]<=0:raise ValueError('segment must start flat')
    begin=int(t[i]);end=begin+SPAN;offset=((begin-BASE)//100)*8;length=(SPAN//100+1)*8
    if begin<START or end>=STOP or offset<0 or offset+length>((STOP-BASE)//100)*8:raise ValueError('segment outside pre-2026 bound')
    data=os.pread(fd,length,offset)
    if len(data)!=length:raise ValueError('short bounded grid read')
    grid=np.frombuffer(data,dtype='<f8');acct=Account(float(equity[i]));positions=[];differences=[];observed_orders=[];entries=[];exits=[];j=i
    for k,price in enumerate(grid):
     ts=begin+100*k;is_decision=j<len(t) and int(t[j])==ts;signal=int(calls[j]) if is_decision else None;mid=None if not np.isfinite(price) or price<=0 else float(price);events=acct.step(ts,mid,signal)
     entries.extend((x['t'],x['side']) for x in events if x['event']=='entry');exits.extend((x['t'],x['side']) for x in events if x['event']=='exit')
     if is_decision:
      view=acct.snapshot(mid);positions.append(int(view['position'])==int(position[j]));differences.append(abs(float(view['equity'])-float(equity[j])) if view['equity'] is not None else float('inf'));observed_orders.append(any(x['event']=='signal' for x in events)==bool(orders[j]));j+=1
    expected_entries=[(int(x['entry']),int(x['side'])) for x in trades if begin<int(x['entry'])<=end];expected_exits=[(int(x['exit']),int(x['side'])) for x in trades if begin<int(x['exit'])<=end]
    if not all(positions) or not all(observed_orders) or max(differences,default=float('inf'))>TOL or entries!=expected_entries or exits!=expected_exits:raise ValueError(f'account segment mismatch seed={seed} policy={policy} equity={max(differences,default=0)} entries={len(entries)}/{len(expected_entries)} exits={len(exits)}/{len(expected_exits)}')
    rows.append({'seed':seed,'policy':policy,'start_utc_ms':begin,'duration_ms':SPAN,'decision_count':len(positions),'entries':len(entries),'exits':len(exits),'max_abs_equity':max(differences),'order_mismatches':0,'position_mismatches':0})
   print(json.dumps({'stage':'6a_archived_account_segments','seed':seed,'cells':len(rows)}),flush=True)
 finally:os.close(fd)
 result={'status':'pass_6a_historical_account_segments','cells':rows,'scope':'For each seed/policy, independently replay a bounded two-hour 2025 segment from the first recorded eligible order (or first flat origin if none).','limitations':['Signals are authenticated archived calls; adapter prediction parity is a separate check.','Two-hour segments do not certify every historical account state or the live service.']};out=ROOT/'receipts/PARTIAL_6A_SEGMENTS.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':result['status'],'cells':len(rows),'total_entries':sum(r['entries'] for r in rows)}),flush=True)
if __name__=='__main__':main()
