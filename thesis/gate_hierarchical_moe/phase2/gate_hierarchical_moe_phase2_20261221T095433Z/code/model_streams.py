"""Reconstruct all nine fixed conditional direction streams without labels."""
import hashlib,json
from pathlib import Path
import numpy as np
from decision_stream import ARMS,pool,infer_gate
P=Path(__file__).resolve().parent.parent

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()

def selected_streams(fold,seed,forecasts,indices):
    fitcfg=P/'GATE_FIT_CONFIG.json';fingerprint=sha(fitcfg);summary=json.loads((P/'review/gate_verification.json').read_text());assert summary['status']=='pass' and summary['gate_fits_verified']==36
    i=np.asarray(indices,dtype=np.int64);t=forecasts['timestamp'][i];h=forecasts['h'][i];pt=forecasts['pT'][i];pm=forecasts['pM'][i];pu=forecasts['pU'][i];k=json.loads((P/f'gates/fold{fold}_K.json').read_text());assert k['fingerprint']==fingerprint
    result={name:pool(name,pt,pm,pu,k['weight'] if name=='K' else None) for name in ('T','M','F','K','U')};weights={}
    for arm,arch in (('A','affine'),('A0','affine'),('N','neural'),('N0','neural')):
        d=json.loads((P/f'gates/fold{fold}_seed{seed}_{arm}.json').read_text());key=f'{fingerprint}:fold{fold}:seed{seed}:arm{arm}';assert d['fingerprint']==key and d['checkpoint_sha256']==sha(P/f'checkpoints/fold{fold}_seed{seed}_{arm}.pt');weights[arm]=infer_gate(h,arch,seed,d['weights']);result[arm]=pool(arm,pt,pm,pu,weights[arm])
    if np.all(pm==.5):
        assert np.array_equal(result['A'],result['A0']) and np.array_equal(result['N'],result['N0'])
    assert set(result)==set(ARMS)
    return t,h,result,weights
