"""Freeze and reload head forecasts/context for B, C and E; never read labels."""
import hashlib,json,os
from pathlib import Path
import numpy as np
from scipy.special import expit
from clock import make_parts
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def atomic(p,x):
 tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n');os.replace(tmp,p)
def main():
 feature=P/'data/development_features.npz';fm=json.loads((P/'review/feature_preparation.json').read_text());assert sha(feature)==fm['sha256'];cfg=P/'HEAD_FIT_CONFIG.json';fingerprint=sha(cfg);hc=json.loads(cfg.read_text());assert hc['dependencies']['code_sha256']['signals.py']==sha(P/'code/signals.py')
 split=json.loads((A/'split_manifest.json').read_text());headpaths=[P/f'heads/fold{f}.json' for f in (1,2,3)];heads=[json.loads(p.read_text()) for p in headpaths];assert all(h['fingerprint']==fingerprint and h['fold']==f for f,h in enumerate(heads,1))
 spec={'scope':'B,C,E forecasts and contexts only; no target or breakout values','features_sha256':sha(feature),'head_config_sha256':fingerprint,'heads_sha256':{str(f):sha(p) for f,p in enumerate(headpaths,1)},'code_sha256':sha(P/'code/prepare_forecasts.py')};p=P/'FORECAST_CONFIG.json'
 if p.exists():assert json.loads(p.read_text())==spec,'incompatible forecast resume'
 else:atomic(p,spec)
 frozen=sha(p)
 with np.load(feature,allow_pickle=False) as ff:feat={k:ff[k] for k in ('timestamp','log_v','T','Z','J','R','I','D')}
 rows=[]
 for fold in (1,2,3):
  part=make_parts(split['folds'][fold-1]);lo=part['B_fit'][0];hi=part['E'][1];idx=np.flatnonzero((feat['timestamp']>=lo)&(feat['timestamp']<hi));t=feat['timestamp'][idx];assert len(t) and np.all(np.diff(t)>0);h=heads[fold-1];gT=h['gains']['T']['gain'];gM=h['gains']['M']['gain'];trp=A/f'runs/phase1/fold{fold}_seed42/transforms.json';assert sha(trp)==hc['dependencies']['transform_hashes'][f'fold{fold}_seed42'];transform=json.loads(trp.read_text());raw=np.column_stack((feat['log_v'][idx],np.abs(feat['T'][idx]),np.abs(feat['Z'][idx])));context=(raw-np.asarray(transform['mean']))/np.maximum(np.asarray(transform['std']),1e-8);context=np.column_stack((context,feat['I'][idx],feat['D'][idx]));pT=expit(gT*feat['T'][idx]);pM=expit(gM*feat['R'][idx]);direct=h['direct'];x=np.column_stack((feat['T'][idx],feat['Z'][idx],feat['J'][idx],feat['R'][idx],context));scale=np.asarray(direct['scale']);z=(x-np.asarray(direct['mean']))/scale;z[:,np.asarray(direct['constant'],dtype=bool)]=0.;w=np.asarray(direct['coefficients']);pU=expit(w[0]+z@w[1:]);assert np.isfinite(context).all() and all(np.isfinite(v).all() and ((0<=v)&(v<=1)).all() for v in (pT,pM,pU));assert np.all(pM[~feat['I'][idx]]==.5)
  target=P/f'data/fold{fold}_forecasts.npz';tmp=P/f'data/fold{fold}_forecasts.tmp.npz';np.savez(tmp,timestamp=t,pT=pT,pM=pM,pU=pU,h=context);os.replace(tmp,target)
  with np.load(target,allow_pickle=False) as z:
   assert set(z.files)=={'timestamp','pT','pM','pU','h'} and np.array_equal(z['timestamp'],t) and np.array_equal(z['pT'],pT) and np.array_equal(z['pM'],pM) and np.array_equal(z['pU'],pU) and np.array_equal(z['h'],context)
  rows.append({'fold':fold,'rows':len(t),'first_ms':int(t[0]),'last_ms':int(t[-1]),'forecast_sha256':sha(target),'head_sha256':sha(headpaths[fold-1])});print('FORECASTS_VERIFIED',fold,len(t),flush=True)
 atomic(P/'review/forecast_preparation.json',{'status':'pass','config_sha256':frozen,'records':rows,'labels_accessed':False,'breakout_accessed':False})
if __name__=='__main__':main()
