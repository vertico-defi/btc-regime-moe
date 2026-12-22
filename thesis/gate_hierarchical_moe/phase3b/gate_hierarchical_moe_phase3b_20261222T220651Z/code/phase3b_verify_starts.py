"""Reproduce authenticated inherited B/C/E bank probabilities without labels."""
import json,os
from pathlib import Path
import numpy as np,torch
from mixture import expert
from training_data import apply_scaler
from phase3b_training import P,P2,P3A,start_states,digest

def main():
 torch.set_num_threads(1);torch.use_deterministic_algorithms(True);cfg=json.loads((P3A/'CONFIG_FROZEN.json').read_text());pre=json.loads((P/'review/preflight.json').read_text())
 if pre.get('status')!='pass':raise ValueError('preflight required')
 features=P2/'data/development_features.npz'
 if digest(features)!='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff':raise ValueError('feature checksum')
 records=[]
 for fold in (1,2,3):
  source=P2/f'data/fold{fold}_forecasts.npz';ref=json.loads((P2/'review/forecast_preparation.json').read_text())['records'][fold-1]
  if digest(source)!=ref['forecast_sha256']:raise ValueError('forecast checksum')
  with np.load(source,allow_pickle=False) as z:t=z['timestamp'];h=z['h']
  with np.load(features,allow_pickle=False) as z:
   ft=z['timestamp'];ix=np.searchsorted(ft,t)
   if np.any(ix>=len(ft)) or not np.array_equal(ft[ix],t):raise ValueError('timestamp join')
   x=np.column_stack((z['T'][ix],z['Z'][ix],z['J'][ix],z['R'][ix],h))
  scaler=P3A/f'models/fold{fold}_scaler.json';rel=scaler.relative_to(P3A).as_posix()
  if digest(scaler)!=cfg['artifact_sha256'][rel]:raise ValueError('scaler checksum')
  x=apply_scaler(x,json.loads(scaler.read_text()))
  for seed in (42,43,44):
   states,_=start_states(fold,seed);source=P3A/f'data/fold{fold}_seed{seed}_bank.npz';rel=source.relative_to(P3A).as_posix()
   if digest(source)!=cfg['artifact_sha256'][rel]:raise ValueError('bank checksum')
   with np.load(source,allow_pickle=False) as z:
    if not np.array_equal(t,z['timestamp']) or not np.array_equal(h,z['h']):raise ValueError('bank join')
    p=z['P'];single=z['p_S']
   maximum=0.
   with torch.no_grad():
    for i,name in enumerate(('E1','E2','E3','E4','S')):
     net=expert(fold,seed,name);net.load_state_dict(states[name]);net.eval();pred=[]
     for start in range(0,len(x),32768):pred.append(torch.sigmoid(net(torch.from_numpy(np.ascontiguousarray(x[start:start+32768])))).numpy().reshape(-1))
     pred=np.concatenate(pred);prior=single if name=='S' else p[:,i];maximum=max(maximum,float(np.max(np.abs(pred-prior))))
     if not np.allclose(pred,prior,rtol=0,atol=1e-12):raise ValueError('inherited probability mismatch '+name)
     for boundary in (.45,.5,.55):
      if not np.array_equal(np.sign(pred-boundary),np.sign(prior-boundary)):raise ValueError('inherited threshold mismatch '+name)
   records.append({'fold':fold,'seed':seed,'rows':len(t),'models':5,'max_abs_error':maximum,'thresholds_identical':True});print('INHERITED_STARTS_VERIFIED',fold,seed,len(t),maximum,flush=True)
 out={'status':'pass','cells':records,'models':45,'B_C_E_prediction_reproduction':True,'outcome_labels_accessed':False};target=P/'review/start_predictions.json';tmp=target.with_suffix('.tmp');tmp.write_text(json.dumps(out,indent=2)+'\n');os.replace(tmp,target)
if __name__=='__main__':main()
