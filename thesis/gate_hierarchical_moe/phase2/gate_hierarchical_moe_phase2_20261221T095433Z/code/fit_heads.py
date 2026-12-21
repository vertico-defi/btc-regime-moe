"""One fixed A-fit directional head and direct benchmark fit per fold.

This produces no E forecasts, E losses, gate fits, trades, or performance.
"""
import hashlib,json,os,platform,sys,time
from pathlib import Path
import numpy as np
import scipy
from clock import make_parts,supervised_mask
from signals import fit_nonnegative_gain,probabilities
from comparators import fit_direct,direct_predict
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';F=ROOT/'experiments/gate_hierarchical_moe_phase1f_20261220T173246Z'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def clean(x):
 if isinstance(x,dict):return {k:clean(v) for k,v in x.items()}
 if isinstance(x,(tuple,list)):return [clean(v) for v in x]
 if isinstance(x,np.ndarray):return x.tolist()
 if isinstance(x,np.generic):return x.item()
 return x
def atomic(p,x):
 tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(clean(x),indent=2,allow_nan=False)+'\n');os.replace(tmp,p)
def main():
 fpath=P/'data/development_features.npz';lpath=P/'data/training_labels.npz'; fm=json.loads((P/'review/feature_preparation.json').read_text());lm=json.loads((P/'review/training_labels_preparation.json').read_text());audit=json.loads((P/'review/training_label_scan.json').read_text());assert fm['status']==lm['status']==audit['status']=='pass' and sha(fpath)==fm['sha256'] and sha(lpath)==lm['sha256']
 prov=F/'review/provenance.json';fconfig=json.loads((F/'CONFIG_FROZEN.json').read_text());assert sha(prov)==fconfig['provenance_sha'];source=json.loads(prov.read_text())['sources'];splitp=A/'split_manifest.json';assert sha(splitp)=='cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f';split=json.loads(splitp.read_text());trans={}
 for fold in (1,2,3):
  per=[]
  for seed in (42,43,44):
   p=A/f'runs/phase1/fold{fold}_seed{seed}/transforms.json';key=p.relative_to(ROOT).as_posix();assert sha(p)==source[key];d=json.loads(p.read_text());per.append(d)
  assert all(per[0]['mean']==d['mean'] and per[0]['std']==d['std'] and per[0]['training_hit_prevalence']==d['training_hit_prevalence'] for d in per);trans[fold]=per[0]
 dependencies={'protocol_sha256':sha(P/'PROTOCOL.md'),'features_sha256':sha(fpath),'labels_sha256':sha(lpath),'split_sha256':sha(splitp),'code_sha256':{q.name:sha(q) for q in (P/'code/fit_heads.py',P/'code/signals.py',P/'code/comparators.py',P/'code/clock.py')},'transform_hashes':{f'fold{f}_seed{s}':sha(A/f'runs/phase1/fold{f}_seed{s}/transforms.json') for f in (1,2,3) for s in (42,43,44)}}
 spec={'scope':'head fits only; not the complete Phase 2 frozen configuration','dependencies':dependencies,'splits':{str(f):make_parts(split['folds'][f-1]) for f in (1,2,3)},'models':['T','M','old_negative_Z_probe','active_J_probe','U'],'scalar_penalty':1e-6,'U_penalty':1e-4,'fitting':'A-fit observed hits only','validation':'A-validation diagnostic only','numpy':np.__version__,'scipy':scipy.__version__,'python':platform.python_version()}
 conf=P/'HEAD_FIT_CONFIG.json'
 if conf.exists():assert json.loads(conf.read_text())==clean(spec),'incompatible head-fit resume'
 else:atomic(conf,spec)
 fingerprint=sha(conf)
 with np.load(fpath,allow_pickle=False) as ff:feat={k:ff[k] for k in ('timestamp','log_v','T','Z','J','R','I','D')}
 with np.load(lpath,allow_pickle=False) as zz:labels={k:zz[k] for k in ('timestamp','label_observed','outcome')}
 pos=np.searchsorted(feat['timestamp'],labels['timestamp']);assert np.all(pos<len(feat['timestamp'])) and np.array_equal(feat['timestamp'][pos],labels['timestamp']);ts=labels['timestamp'];ys=labels['outcome'];obs=labels['label_observed'];assert np.all(np.sign(feat['R'][feat['I']])==np.sign(feat['J'][feat['I']]))
 for fold in (1,2,3):
  target=P/f'heads/fold{fold}.json';target.parent.mkdir(exist_ok=True)
  if target.exists():
   previous=json.loads(target.read_text());assert previous['fingerprint']==fingerprint and previous['fold']==fold;print('HEAD_REUSE',fold,flush=True);continue
  part=make_parts(split['folds'][fold-1]);fitmask=supervised_mask(ts,*part['A_fit'])&obs&((ys==1)|(ys==2));valmask=supervised_mask(ts,*part['A_validation'])&obs&((ys==1)|(ys==2));ii=pos[fitmask];vi=pos[valmask];y=(ys[fitmask]==1).astype(float);yv=(ys[valmask]==1).astype(float);assert len(np.unique(y))==2 and len(np.unique(yv))==2
  def context(i):
   d=trans[fold];base=np.column_stack((feat['log_v'][i],np.abs(feat['T'][i]),np.abs(feat['Z'][i])));c=(base-np.asarray(d['mean']))/np.maximum(np.asarray(d['std']),1e-8);return np.column_stack((c,feat['I'][i],feat['D'][i]))
  def dx(i):return np.column_stack((feat['T'][i],feat['Z'][i],feat['J'][i],feat['R'][i],context(i)))
  features={'T':feat['T'][ii],'M':feat['R'][ii],'old_negative_Z_probe':-feat['Z'][ii],'active_J_probe':feat['I'][ii]*feat['J'][ii]};gains={k:fit_nonnegative_gain(x,y) for k,x in features.items()};direct=fit_direct(dx(ii),y)
  vfeatures={'T':feat['T'][vi],'M':feat['R'][vi],'old_negative_Z_probe':-feat['Z'][vi],'active_J_probe':feat['I'][vi]*feat['J'][vi]}
  def score(p):
   eps=np.finfo(float).eps;return float(-np.mean(yv*np.log(np.clip(p,eps,1))+(1-yv)*np.log1p(-np.clip(p,0,1-eps))))
  scores={k:score(probabilities(x,gains[k]['gain'])) for k,x in vfeatures.items()};scores['U']=score(direct_predict(dx(vi),direct));out={'fold':fold,'fingerprint':fingerprint,'train_hits':int(len(y)),'train_upper':int(y.sum()),'validation_hits':int(len(yv)),'validation_upper':int(yv.sum()),'active_training_hits':int(feat['I'][ii].sum()),'gains':gains,'direct':direct,'validation_logloss':scores,'fit_end_ms':part['A_fit'][1],'validation_end_ms':part['A_validation'][1],'not_E_performance':True};atomic(target,out);print('HEAD_COMPLETE',fold,'train_hits',len(y),'validation_hits',len(yv),flush=True)
if __name__=='__main__':main()
