"""Bounded pre-2026 account-path parity for Phase 5B and 5C policies."""
import hashlib,json,os,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE))
from account import Account
P5B=EX/'gate_hierarchical_moe_phase5b_20261226T110718Z';P5C=EX/'gate_hierarchical_moe_phase5c_20261226T174325Z';P6=EX/'gate_hierarchical_moe_phase6a_20261226T213001Z';GRID=EX.parent/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat';BASE=1625097600000;START=1735689600000;STOP=1767225600000;SPAN=7200000;TOL=2e-10

def readj(p):return json.loads(p.read_text())
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()
def main():
 ff=P6/'forecasts/fold3';commit=readj(ff/'COMMIT.json')
 if sha(ff/'arrays.npz')!=commit['arrays_sha256'] or sha(ff/'binding.json')!=commit['binding_sha256']:raise ValueError('timestamp source commitment mismatch')
 with np.load(ff/'arrays.npz',allow_pickle=False) as z:t=z['timestamp']
 if len(t)!=522725 or np.any(t<START) or np.any(t>=STOP) or np.any(np.diff(t)<=0):raise ValueError('reserved or invalid forecast clock')
 tsha=hashlib.sha256(t.tobytes()).hexdigest();rows=[];fd=os.open(GRID,os.O_RDONLY)
 try:
  for phase,root,policies in (('5B',P5B,('E1','E2','E3','E4','E5','E6','F4','Z6','F6','K4','K6','ACT6')),('5C',P5C,('K6N',))):
   design=sha(root/'DESIGN_FROZEN.json')
   for seed in (42,43,44):
    for policy in policies:
     folder=root/'accounts'/f'fold3_e{seed}_{policy}_p20';commit=readj(folder/'COMMIT.json');binding=readj(folder/'binding.json')
     if binding.get('lo')!=START or binding.get('end')!=STOP or binding.get('annual_guard_end')!=STOP or binding.get('design_sha256')!=design or binding.get('timestamp_sha256')!=tsha:raise ValueError('account binding or chronology mismatch '+folder.name)
     if sha(folder/'arrays.npz')!=commit['arrays_sha256'] or sha(folder/'binding.json')!=commit['binding_sha256']:raise ValueError('account commitment mismatch '+folder.name)
     with np.load(folder/'arrays.npz',allow_pickle=False) as z:orders=z['orders'];available=z['available'];position=z['position'];equity=z['equity'];calls=z['calls'];trades=z['trades']
     if any(len(x)!=len(t) for x in (orders,available,position,equity,calls)):raise ValueError('account shape mismatch')
     valid=available & (position==0) & np.isfinite(equity) & (equity>0) & (t+SPAN<STOP);candidates=np.flatnonzero(valid & orders);fallback=np.flatnonzero(valid);i=int(candidates[0]) if len(candidates) else int(fallback[0]) if len(fallback) else -1
     if i<0:raise ValueError('no flat bounded starting origin')
     begin=int(t[i]);end=begin+SPAN;offset=((begin-BASE)//100)*8;length=(SPAN//100+1)*8
     if begin<START or end>=STOP or offset<0 or offset+length>((STOP-BASE)//100)*8:raise ValueError('reserved historical bound')
     data=os.pread(fd,length,offset)
     if len(data)!=length:raise ValueError('short bounded grid read')
     acct=Account(float(equity[i]));positions=[];differences=[];observed_orders=[];entries=[];exits=[];j=i
     for k,price in enumerate(np.frombuffer(data,dtype='<f8')):
      ts=begin+100*k;decision=j<len(t) and int(t[j])==ts;signal=int(calls[j]) if decision else None;mid=None if not np.isfinite(price) or price<=0 else float(price);events=acct.step(ts,mid,signal)
      entries.extend((x['t'],x['side']) for x in events if x['event']=='entry');exits.extend((x['t'],x['side']) for x in events if x['event']=='exit')
      if decision:
       view=acct.snapshot(mid);positions.append(int(view['position'])==int(position[j]));differences.append(abs(float(view['equity'])-float(equity[j])) if view['equity'] is not None else float('inf'));observed_orders.append(any(x['event']=='signal' for x in events)==bool(orders[j]));j+=1
     expected_entries=[(int(x['entry']),int(x['side'])) for x in trades if begin<int(x['entry'])<=end];expected_exits=[(int(x['exit']),int(x['side'])) for x in trades if begin<int(x['exit'])<=end]
     if not all(positions) or not all(observed_orders) or max(differences,default=float('inf'))>TOL or entries!=expected_entries or exits!=expected_exits:raise ValueError('bounded segment mismatch '+folder.name)
     rows.append({'phase':phase,'seed':seed,'policy':policy,'start_utc_ms':begin,'duration_ms':SPAN,'decision_count':len(positions),'entries':len(entries),'exits':len(exits),'max_abs_equity':max(differences),'order_mismatches':0,'position_mismatches':0,'account_commit_sha256':sha(folder/'COMMIT.json')})
    print(json.dumps({'stage':'bounded_historical_5bc_segments','phase':phase,'seed':seed,'verified_cells':len(rows)}),flush=True)
 finally:os.close(fd)
 result={'status':'pass_5bc_historical_account_segments_only','cells':rows,'source_sha256':sha(Path(__file__)),'scope':'Authenticated archived calls and two-hour pre-2026 account segments; no live data.','limitations':['Does not certify live inputs, adapter parity, full account paths, alias merging or production enrollment.']};out=ROOT/'receipts/PARTIAL_5BC_SEGMENTS.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':result['status'],'cells':len(rows),'entries':sum(r['entries'] for r in rows)}),flush=True)
if __name__=='__main__':main()
