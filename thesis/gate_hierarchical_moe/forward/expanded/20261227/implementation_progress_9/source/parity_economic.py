"""Bounded one-origin parity for 5B economic and 5C neutral-slot candidates."""
import hashlib,json,os,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));from economic import load
B=EX/'gate_hierarchical_moe_phase5b_20261226T110718Z';C=EX/'gate_hierarchical_moe_phase5c_20261226T174325Z';STOP=1767225600000
POLICIES=('E1','E2','E3','E4','E5','E6','F4','Z6','F6','K4','K6','ACT6')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def readj(p):return json.loads(p.read_text())
def main():
 if readj(C/'PHASE5C_COMPLETE.json').get('status')!='PHASE5C_COMPLETE':raise ValueError('5C acceptance')
 model=load();rows=[]
 for seed in (42,43,44):
  folder=B/'forecasts'/f'fold3_e{seed}';c=readj(folder/'COMMIT.json')
  if c['arrays_sha256']!=sha(folder/'arrays.npz') or c['binding_sha256']!=sha(folder/'binding.json'):raise ValueError('5B forecast commitment')
  with np.load(folder/'arrays.npz',allow_pickle=False) as z:t=z['timestamp'];s=z['signals'];h=z['experts'];p=z['policies'];selected=z['selected'];breakout=z['breakout']
  if len(t)!=522725 or np.any(t>=STOP) or np.any(np.diff(t)<=0) or s.shape!=(len(t),6) or h.shape!=(len(t),6) or p.shape!=(len(t),12):raise ValueError('forecast axes')
  ad=C/'accounts'/f'fold3_e{seed}_K6N_p20';ac=readj(ad/'COMMIT.json')
  if ac['arrays_sha256']!=sha(ad/'arrays.npz') or ac['binding_sha256']!=sha(ad/'binding.json'):raise ValueError('5C account commitment')
  with np.load(ad/'arrays.npz',allow_pickle=False) as z:calls=z['calls'];scheduled=z['scheduled']
  ids=np.unique(np.r_[np.linspace(0,len(t)-1,96,dtype=int),*[np.argsort(abs(p[:,j]-edge))[:10] for j in range(12) for edge in (.45,.55)],np.argsort(abs(breakout-.2))[:10]])
  error=0.;eh=0.;es=0.;call_mismatch=0
  for i in ids:
   predicted,heads=model.predict(s[i]);error=max(error,max(abs(predicted[name]-float(p[i,j])) for j,name in enumerate(POLICIES)));eh=max(eh,float(np.max(abs(heads-h[i]))));es=max(es,abs(predicted['S']-float(selected[i])));expected=0 if not scheduled[i] or breakout[i]<.2 else (1 if predicted['K6N']>=.55 else -1 if predicted['K6N']<=.45 else 0);call_mismatch+=int(expected!=calls[i])
  if error>1e-12 or eh>1e-12 or es>1e-12 or call_mismatch:raise ValueError(f'economic parity failed {seed} {error} {eh} {es} {call_mismatch}')
  rows.append({'seed':seed,'origins':len(ids),'max_policy_error':error,'max_head_error':eh,'max_selected_error':es,'neutral_slot_call_mismatches':call_mismatch})
 result={'status':'pass_sampled_5b_5c_economic_parity','cells':rows,'adapter_sha256':sha(HERE/'economic.py'),'scope':'bounded historical signal inputs; 12 economic policies, selected expert and 5C neutral-slot calls','limitations':['OP and OL inherited 4A controls, live features, breakout inference, account replay and prospective behavior remain unverified.']};p=ROOT/'receipts/PARTIAL_ECONOMIC_PARITY.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
