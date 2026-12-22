"""Read-only bounded Phase 2 feature/cache and Phase 3A scaler checks."""
import json
from pathlib import Path
import numpy as np
from clock import make_parts
from training_data import training_rows,fit_scaler
from fit_core import sha
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];P1=ROOT/'experiments/gate_hierarchical_moe';P2=ROOT/'experiments/gate_hierarchical_moe_phase2_20261221T095433Z'
def arrays():
 pre=json.loads((P/'review/preflight.json').read_text())
 if pre.get('status')!='pass':raise ValueError('bounded preflight required')
 features=P2/'data/development_features.npz';labels=P2/'data/training_labels.npz'
 if sha(features)!='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff' or sha(labels)!='4da678aa0bc328e841332ca6979ed0a106ef953bb51441e137d66c6e0f65fcd9':raise ValueError('cached training input mismatch')
 with np.load(features,allow_pickle=False) as z:f={k:z[k] for k in ('timestamp','log_v','T','Z','J','R','I','D')}
 with np.load(labels,allow_pickle=False) as z:l={k:z[k] for k in ('timestamp','label_observed','outcome')}
 return f,l

def verify_scaler(fold,features,labels):
 split=P1/'split_manifest.json'
 if sha(split)!='cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f':raise ValueError('split mismatch')
 parts=make_parts(json.loads(split.read_text())['folds'][fold-1]);config=P2/'CONFIG_FROZEN.json';head=P2/'HEAD_FIT_CONFIG.json';forecast=P2/'FORECAST_CONFIG.json'
 if sha(config)!='dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5':raise ValueError('Phase 2 config mismatch')
 c=json.loads(config.read_text())
 if sha(head)!=c['artifact_sha256']['HEAD_FIT_CONFIG.json'] or sha(forecast)!=c['artifact_sha256']['FORECAST_CONFIG.json']:raise ValueError('Phase 2 config dependency mismatch')
 transform=P1/f'runs/phase1/fold{fold}_seed42/transforms.json'
 if sha(transform)!=json.loads(head.read_text())['dependencies']['transform_hashes'][f'fold{fold}_seed42']:raise ValueError('transform mismatch')
 tf=json.loads(transform.read_text());train=training_rows(features,labels,*parts['A_fit'],tf['mean'],tf['std']);valid=training_rows(features,labels,*parts['A_validation'],tf['mean'],tf['std']);expected=json.loads((P/'review/preflight.json').read_text())['training_part_counts'][fold-1]['hit_counts']
 if [len(train['target']),len(valid['target'])]!=expected[:2]:raise ValueError('A support mismatch')
 sc=fit_scaler(train['X']);hp=P2/f'heads/fold{fold}.json'
 if sha(hp)!=json.loads(forecast.read_text())['heads_sha256'][str(fold)]:raise ValueError('historic head mismatch')
 old=json.loads(hp.read_text())['direct']
 if not np.allclose(sc['mean'],old['mean'],rtol=0,atol=1e-12) or not np.allclose(sc['scale'],old['scale'],rtol=0,atol=1e-12) or not np.array_equal(sc['constant'],old['constant']):raise ValueError('A scaler reference mismatch')
 return parts,sc
