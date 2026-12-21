"""Audit selected gate checkpoints and exact paired neutral identities, without E data."""
import hashlib,json
from pathlib import Path
import numpy as np,torch
P=Path(__file__).resolve().parent.parent

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def main():
 cfg=P/'GATE_FIT_CONFIG.json';fingerprint=sha(cfg);summary=json.loads((P/'review/gate_fitting.json').read_text());assert summary['status']=='pass' and summary['gate_config_sha256']==fingerprint;checks=[];equal=[]
 for fold in (1,2,3):
  head=json.loads((P/f'heads/fold{fold}.json').read_text());k=json.loads((P/f'gates/fold{fold}_K.json').read_text());assert k['fingerprint']==fingerprint and 0<=k['weight']<=1
  for seed in (42,43,44):
   rows={}
   for arm in ('A','A0','N','N0'):
    p=P/f'gates/fold{fold}_seed{seed}_{arm}.json';cpath=P/f'checkpoints/fold{fold}_seed{seed}_{arm}.pt';d=json.loads(p.read_text());key=f'{fingerprint}:fold{fold}:seed{seed}:arm{arm}';assert d['fingerprint']==key and d['checkpoint_sha256']==sha(cpath);checkpoint=torch.load(cpath,map_location='cpu',weights_only=False);assert checkpoint['spec']['fingerprint']==key and checkpoint['epoch']==d['final_epoch'] and checkpoint['best_epoch']==d['best_epoch'] and checkpoint['history']==d['history'];assert d['final_epoch']<=300 and len(d['history'])==d['final_epoch'];best=float('inf');epoch=0;stale=0
    for i,r in enumerate(d['history'],1):
     assert r['epoch']==i and all(np.isfinite(r[k]) for k in ('train_loss','validation_loss','gradient_norm_max','saturated_fraction')) and 0<=r['saturated_fraction']<=1
     if r['validation_loss']<best-1e-7:best=r['validation_loss'];epoch=i;stale=0
     else:stale+=1
    assert epoch==d['best_epoch'] and best==d['best_validation_loss'] and (stale>=20 or d['final_epoch']==300)
    assert set(d['weights'])==set(checkpoint['best'])
    for key2,value in d['weights'].items():assert np.array_equal(np.asarray(value),checkpoint['best'][key2].numpy())
    rows[arm]=d;checks.append({'fold':fold,'seed':seed,'arm':arm,'best_epoch':epoch,'final_epoch':d['final_epoch'],'checkpoint_sha256':sha(cpath)})
   if head['gains']['M']['gain']==0:
    for real,neutral in (('A','A0'),('N','N0')):
     x,y=rows[real],rows[neutral];assert x['weights']==y['weights'] and x['history']==y['history'] and x['best_epoch']==y['best_epoch'];equal.append({'fold':fold,'seed':seed,'arms':[real,neutral],'equal_weights_and_histories':True})
 assert len(checks)==36;out={'status':'pass','gate_fits_verified':len(checks),'zero_M_paired_identical':equal,'records':checks,'no_E_outcomes_accessed':True};(P/'review/gate_verification.json').write_text(json.dumps(out,indent=2)+'\n');print('GATES_VERIFIED',len(checks),'ZERO_M_IDENTITIES',len(equal),flush=True)
if __name__=='__main__':main()
