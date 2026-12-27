"""Reconstruct all bounded fold-3 HMM states using the live causal step."""
import hashlib,json,os,sys,time
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));from regime import Filter
P=EX/'gate_hierarchical_moe_phase5a_20261225T152253Z';SIX=EX/'gate_hierarchical_moe_phase6a_20261226T213001Z';CUTOFF=1767225600000

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def readj(p):return json.loads(p.read_text())
def main():
 if sha(SIX/'DESIGN_FROZEN.json')!='69979ccc9ae91a4be630d47a684d3fc8938a9b40966bc53d352271516e3e6706':raise ValueError('Phase 6A design mismatch')
 audit=readj(SIX/'receipts/HMM_PARENT_BINDINGS.json');clock=readj(P/'receipts/hmm_clock_join.json');rec=next(x for x in audit['folds'] if x['fold']==3);source=P/'data/hmm_emissions.npz';folder=P/'hmm/fold3';parameters=folder/'selected.npz';filtered=folder/'filtered.npz';selection=readj(folder/'SELECTED.json');marker=readj(folder/'FILTERED.json')
 if audit['status']!='pass_parent_hmm_clock_and_array_bindings' or clock.get('status')!='pass_clock_join' or clock.get('rows')!=2040251 or sha(source)!=clock['output_sha256'] or sha(parameters)!=rec['parameters_sha256'] or sha(parameters)!=selection['parameters_sha256'] or sha(filtered)!=rec['filtered_sha256'] or sha(filtered)!=marker['arrays_sha256'] or marker['model_sha256']!=sha(folder/'SELECTED.json'):raise ValueError('HMM source chain')
 with np.load(source,allow_pickle=False) as z:t=z['timestamp'];raw=z['raw']
 with np.load(filtered,allow_pickle=False) as z:ft=z['timestamp'];stored=z['q'];resets=z['reset']
 with np.load(parameters,allow_pickle=False) as z:f=Filter(z['pi'],z['P'],z['mu'],z['var'],z['mean'],z['std'])
 if t.shape!=(2040251,) or raw.shape!=(len(t),2) or stored.shape!=(len(t),6) or not np.array_equal(t,ft) or np.any(t>=CUTOFF) or np.any(np.diff(t)<=0) or not np.array_equal(resets,np.r_[True,np.diff(t)!=60000]):raise ValueError('invalid bounded HMM source')
 start=time.monotonic();err=0.;reset_count=0
 for i in range(len(t)):
  q,reset=f.update(int(t[i]),raw[i]);err=max(err,float(np.max(abs(q-stored[i]))));reset_count+=int(reset)
  if reset!=bool(resets[i]):raise ValueError('reset mismatch '+str(i))
  if (i+1)%250000==0:print(json.dumps({'stage':'hmm_causal_parity','verified_rows':i+1,'total':len(t),'max_abs_error':err,'elapsed_seconds':round(time.monotonic()-start,1)}),flush=True)
 if err>1e-10:raise ValueError('HMM parity error '+str(err))
 result={'status':'pass_bounded_fold3_causal_hmm_parity','rows':len(t),'reset_count':reset_count,'max_abs_error':err,'limit':1e-10,'elapsed_seconds':round(time.monotonic()-start,3),'source_sha256':clock['output_sha256'],'parameters_sha256':rec['parameters_sha256'],'filtered_sha256':rec['filtered_sha256'],'adapter_sha256':sha(HERE/'regime.py'),'limitations':['Historical causal HMM check only; no live initialization, feature, breakout or complete policy parity certified.']};p=ROOT/'receipts/PARTIAL_6A_HMM_PARITY.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
