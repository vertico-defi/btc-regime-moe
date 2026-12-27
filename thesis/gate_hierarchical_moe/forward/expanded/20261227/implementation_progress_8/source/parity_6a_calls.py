"""Reconcile 2025 6A scheduled calls to frozen forecasts, not live evidence."""
import hashlib,json,os,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent
P6=EX/'gate_hierarchical_moe_phase6a_20261226T213001Z';P5=EX/'gate_hierarchical_moe_phase5b_20261226T110718Z';START=1735689600000;STOP=1767225600000
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def readj(p):return json.loads(p.read_text())
def main():
 folder=P6/'forecasts/fold3';path=folder/'arrays.npz';commit=readj(folder/'COMMIT.json')
 with np.load(path,allow_pickle=False) as z:
  t=z['timestamp']
  if len(t)!=522725 or np.any(t<START) or np.any(t>=STOP) or np.any(np.diff(t)<=0):raise ValueError('reserved or invalid 6A clock')
  p=z['probabilities']
 if sha(path)!=commit['arrays_sha256'] or sha(folder/'binding.json')!=commit['binding_sha256'] or p.shape!=(len(t),5):raise ValueError('6A forecast commitment')
 counts=[]
 for seed in (42,43,44):
  f=P5/'forecasts'/f'fold3_e{seed}';c=readj(f/'COMMIT.json');source=f/'arrays.npz'
  with np.load(source,allow_pickle=False) as z:
   tt=z['timestamp']
   if not np.array_equal(t,tt):raise ValueError('breakout clock mismatch')
   b=z['breakout']
  if sha(source)!=c['arrays_sha256'] or sha(f/'binding.json')!=c['binding_sha256']:raise ValueError('breakout commitment')
  for j,name in enumerate(('G','GC','H','S','P')):
   a=P6/'accounts'/f'fold3_e{seed}_{name}_p20';mark=readj(a/'COMMIT.json');binding=readj(a/'binding.json');source=a/'arrays.npz'
   if binding['lo']!=START or binding['end']!=STOP or binding['annual_guard_end']!=STOP or binding['screen']!='p20' or mark['key']!=a.name:raise ValueError('unexpected account boundary')
   if sha(source)!=mark['arrays_sha256'] or sha(a/'binding.json')!=mark['binding_sha256']:raise ValueError('account binding')
   with np.load(source,allow_pickle=False) as z:actual=z['calls'];scheduled=z['scheduled']
   expected_scheduled=t+600200<STOP;expected=np.where(expected_scheduled&(b>=.2),np.where(p[:,j]>=.55,1,np.where(p[:,j]<=.45,-1,0)),0)
   if not np.array_equal(scheduled,expected_scheduled) or not np.array_equal(actual,expected):raise ValueError('6A call mismatch '+a.name)
   counts.append({'seed':seed,'policy':name,'rows':len(t),'scheduled':int(scheduled.sum()),'call_mismatches':0})
  print(json.dumps({'stage':'6a_archived_call_reconciliation','seed':seed,'policies':len(counts)}),flush=True)
 out={'status':'pass_6a_archived_scheduled_calls','cells':counts,'rows_per_cell':len(t),'scope':'All 2025 saved 6A p20 scheduled calls, using authenticated saved breakout and probability arrays.','limitations':['This archived-array reconciliation does not independently replay accounting or by itself verify the live adapter.','The year-end historical guard is not a continuous prospective enrollment rule.']};pout=ROOT/'receipts/PARTIAL_6A_CALLS.json';fd=os.open(pout,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(out,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({'status':out['status'],'cells':len(counts),'rows_per_cell':len(t)}),flush=True)
if __name__=='__main__':main()
