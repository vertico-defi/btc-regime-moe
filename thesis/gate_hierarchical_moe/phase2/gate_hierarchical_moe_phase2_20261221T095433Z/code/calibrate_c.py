"""Scoring-only C calibration of frozen Phase 2 conditional streams."""
import hashlib,json,os,sys
from pathlib import Path
import numpy as np
from scipy.special import expit,logit
from clock import make_parts,supervised_mask
from model_streams import selected_streams,sha
from decision_stream import ARMS
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe'
def atomic(p,x):
 p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.tmp');tmp.write_text(json.dumps(x,indent=2,allow_nan=False)+'\n');os.replace(tmp,p)
def main():
 manifest=A/'RUN_MANIFEST.json';assert sha(manifest)=='f332fe6bb95e30f32314eaf6e15e6790a3883d88ef8574e8710ac0c361b062bf';original=A/'phase1_models.py';assert sha(original)==json.loads(manifest.read_text())['files']['phase1_models.py'];sys.path.insert(1,str(A));import phase1_models;assert Path(phase1_models.__file__).resolve()==original.resolve()
 labels=P/'data/training_labels.npz';lm=json.loads((P/'review/training_labels_preparation.json').read_text());assert sha(labels)==lm['sha256'];fmeta=json.loads((P/'review/forecast_preparation.json').read_text());gatecheck=json.loads((P/'review/gate_verification.json').read_text());assert fmeta['status']==gatecheck['status']=='pass';split=json.loads((A/'split_manifest.json').read_text());
 with np.load(labels,allow_pickle=False) as z:ts=z['timestamp'];observed=z['label_observed'];outcome=z['outcome']
 spec={'scope':'C-only scoring calibration; no trading changes or E scoring','labels_sha256':sha(labels),'forecast_hashes':{str(x['fold']):x['forecast_sha256'] for x in fmeta['records']},'gate_config_sha256':sha(P/'GATE_FIT_CONFIG.json'),'phase1_calibration_source_sha256':sha(original),'code_sha256':{x:sha(P/'code'/x) for x in ('calibrate_c.py','model_streams.py','decision_stream.py')},'penalty':1e-4,'intercept':False,'seeds':[42,43,44]};config=P/'C_CALIBRATION_CONFIG.json'
 if config.exists():assert json.loads(config.read_text())==spec,'incompatible calibration resume'
 else:atomic(config,spec)
 fingerprint=sha(config);count=0
 for fold in (1,2,3):
  fp=P/f'data/fold{fold}_forecasts.npz';record=fmeta['records'][fold-1];assert sha(fp)==record['forecast_sha256']
  with np.load(fp,allow_pickle=False) as z:forecast={k:z[k] for k in z.files}
  part=make_parts(split['folds'][fold-1]);rows=np.flatnonzero(supervised_mask(ts,*part['C']));obs=observed[rows];y0=outcome[rows];rows=rows[obs&((y0==1)|(y0==2))];positions=np.searchsorted(forecast['timestamp'],ts[rows]);assert np.all(positions<len(forecast['timestamp'])) and np.array_equal(forecast['timestamp'][positions],ts[rows]);y=(outcome[rows]==1).astype(float);assert len(y)>0 and len(np.unique(y))==2
  for seed in (42,43,44):
   _,_,streams,_=selected_streams(fold,seed,forecast,positions)
   for arm in ARMS:
    dest=P/f'calibration/fold{fold}_seed{seed}_{arm}.json'
    if dest.exists():d=json.loads(dest.read_text());assert d['fingerprint']==fingerprint and d['fold']==fold and d['seed']==seed and d['arm']==arm
    else:
     p=streams[arm];cal=phase1_models.calibrate(p,y,intercept=False,penalty=1e-4);s=float(cal['slope']);assert np.isfinite(s) and s>0 and cal['intercept']==0.;x=logit(np.clip(p,1e-12,1-1e-12));upper=logit(.55);lower=logit(.45);a=(x>=upper);b=(s*x>=s*upper);c=(x<=lower);d=(s*x<=s*lower);assert np.array_equal(a,b) and np.array_equal(c,d);transformed=np.where(p==.5,.5,expit(s*x));assert np.all(transformed[p==.5]==.5);info={'fold':fold,'seed':seed,'arm':arm,'fingerprint':fingerprint,'C_hits':len(y),'C_upper':int(y.sum()),'calibration':cal,'effective_raw_upper':float(expit(upper/s)),'effective_raw_lower':float(expit(lower/s)),'identity_threshold_in_logit_space':True,'exact_neutral_ties':True,'trading_uses_calibration':False};atomic(dest,info)
    count+=1
   print('C_CALIBRATION_COMPLETE',fold,seed,flush=True)
 assert count==81;atomic(P/'review/C_calibration_verification.json',{'status':'pass','config_sha256':fingerprint,'keys':count,'E_outcomes_accessed':False,'trading_uses_calibration':False})
if __name__=='__main__':main()
