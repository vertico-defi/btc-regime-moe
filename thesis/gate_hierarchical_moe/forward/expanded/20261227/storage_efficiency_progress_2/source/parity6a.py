"""Bounded 2025 directional adapter check; NOT live enrollment certification."""
import hashlib,json,os,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));from regime import predict
SIX=EX/'gate_hierarchical_moe_phase6a_20261226T213001Z';FIVE=EX/'gate_hierarchical_moe_phase5b_20261226T110718Z';HMM=EX/'gate_hierarchical_moe_phase5a_20261225T152253Z';CUTOFF=1767225600000

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def readj(p):return json.loads(p.read_text())
def main():
 if sha(SIX/'DESIGN_FROZEN.json')!='69979ccc9ae91a4be630d47a684d3fc8938a9b40966bc53d352271516e3e6706' or sha(SIX/'review/accepted/phase6a_regime_specialization_review_small.zip')!='0b5642e0aa349db3042c7372962eebae5af96a21e75ee1f44aa621b9feb7c594' or readj(SIX/'PHASE6A_COMPLETE.json').get('status')!='PHASE6A_COMPLETE':raise ValueError('Phase 6A acceptance binding')
 fitdir=SIX/'fits/fold3';fc=readj(fitdir/'COMMIT.json');forecastdir=SIX/'forecasts/fold3';pc=readj(forecastdir/'COMMIT.json');binding=readj(forecastdir/'binding.json')
 if fc['payload_sha256']!=sha(fitdir/'payload.json') or fc['binding_sha256']!=sha(fitdir/'binding.json') or pc['arrays_sha256']!=sha(forecastdir/'arrays.npz') or pc['binding_sha256']!=sha(forecastdir/'binding.json') or binding['fit_commit_sha256']!=sha(fitdir/'COMMIT.json'):raise ValueError('frozen forecast/fit binding')
 fit=readj(fitdir/'payload.json')
 with np.load(forecastdir/'arrays.npz',allow_pickle=False) as z:t=z['timestamp'];saved=z['probabilities'];heads=z['heads']
 if len(t)!=522725 or np.any(t>=CUTOFF) or np.any(np.diff(t)<=0) or saved.shape!=(len(t),5) or heads.shape!=(len(t),4,6):raise ValueError('forecast time bounds')
 arrays=[];times=[]
 for month in range(1,13):
  key=f'2025-{month:02d}';p=FIVE/'features'/f'{key}.npz';receipt=readj(FIVE/'receipts/features'/f'{key}.json')
  if receipt.get('status')!='verified' or receipt.get('output_sha256')!=sha(p):raise ValueError('signal source binding '+key)
  with np.load(p,allow_pickle=False) as z:times.append(z['timestamp']);arrays.append(z['signal_fold3'])
 ts=np.concatenate(times);S=np.concatenate(arrays)
 if not np.array_equal(ts,t) or np.any(ts>=CUTOFF) or S.shape!=(len(t),6):raise ValueError('signal clock')
 hp=HMM/'hmm/fold3/filtered.npz';marker=readj(hp.parent/'FILTERED.json')
 if sha(hp)!=marker['arrays_sha256'] or binding['state_sha256']!=marker['arrays_sha256']:raise ValueError('state binding')
 with np.load(hp,allow_pickle=False) as z:ht=z['timestamp'];q=z['q']
 if np.any(ht>=CUTOFF) or np.any(np.diff(ht)<=0):raise ValueError('reserved state clock')
 ids=np.unique(np.r_[np.linspace(0,len(t)-1,96,dtype=int),*[np.argsort(abs(saved[:,j]-edge))[:10] for j in range(5) for edge in (.45,.55)]])
 pos=np.searchsorted(ht,t[ids])
 if np.any(pos>=len(ht)) or not np.array_equal(ht[pos],t[ids]):raise ValueError('state clock join')
 err=0.;eh=0.;mismatch=0
 for k,j in enumerate(ids):
  pp,hh=predict(S[j],fit['scale'],q[pos[k]],fit);err=max(err,float(np.max(abs(pp-saved[j]))));eh=max(eh,float(np.max(abs(hh-heads[j]))));mismatch+=int(np.any(np.where(pp>=.55,1,np.where(pp<=.45,-1,0))!=np.where(saved[j]>=.55,1,np.where(saved[j]<=.45,-1,0))))
 if err>1e-12 or eh>1e-12 or mismatch:raise ValueError(f'6A directional parity failed error={err} head_error={eh} decisions={mismatch}')
 result={'status':'pass_partial_6a_directional_parity','rows':len(ids),'clock':'bounded 2025','policies':['G','GC','H','S','P'],'max_absolute_probability_error':err,'max_absolute_head_error':eh,'decision_mismatches':mismatch,'limitations':['Saved historical signals and filtered HMM states were inputs to this numerical adapter check. Live feature construction, causal filter reconstruction, breakout and complete policy parity remain unverified.','Not a deployment or enrollment receipt.'],'fit_payload_sha256':fc['payload_sha256'],'forecast_arrays_sha256':pc['arrays_sha256'],'adapter_sha256':sha(HERE/'regime.py')}
 p=ROOT/'receipts/PARTIAL_6A_DIRECTIONAL_PARITY.json';data=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode();fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
