"""Frozen Phase-1 heads and matched Phase-1B gate fits (not launched)."""
from pathlib import Path
import hashlib,json,sys
import numpy as np,pandas as pd,torch
from scipy.special import expit,logit
P=Path(__file__).resolve().parent;B=P.parent/'gate_hierarchical_moe';sys.path.insert(0,str(B))
from phase1_models import Head,Gate,fit_resumable,calibrate,gate_loss

def ms(v):return int(pd.Timestamp(v).timestamp()*1000)
def run(fold,seed,budget,*,out_override=None,interrupt=False):
 torch.set_num_threads(1);f=pd.read_csv(B/'data/phase0_corrected.csv');v=pd.read_csv(B/'data/features.csv');assert np.array_equal(f.decision_utc_ms,v.decision_utc_ms);t=f.decision_utc_ms.to_numpy('int64');sp=json.loads((B/'split_manifest.json').read_text())['folds'][fold-1];source=B/f'runs/phase1/fold{fold}_seed{seed}';cfg=json.loads((source/'transforms.json').read_text());raw=np.column_stack([v.log_vol.to_numpy(),abs(v.trend.to_numpy()),abs(v.z.to_numpy())]);c=(raw-np.array(cfg['mean']))/np.array(cfg['std']);T=v.trend.to_numpy();Z=v.z.to_numpy();valid=f.eligible_at_t.to_numpy(bool)&np.isfinite(c).all(1)&np.isfinite(T)&np.isfinite(Z);obs=f.label_observed.to_numpy(bool);hit=f.outcome.isin([1,2]).to_numpy();up=(f.outcome.to_numpy()==1).astype('float32')
 a,b=map(ms,sp['B']);cut=a+int((b-a)*.85);tr=valid&obs&hit&(t>=a)&(t<cut)&(t+600200<cut);va=valid&obs&hit&(t>=cut)&(t+600200<b)
 if not tr.any() or not va.any():raise ValueError('missing B support')
 ix=np.flatnonzero(valid);tt=torch.tensor(T[ix,None],dtype=torch.float32);zz=torch.tensor(Z[ix,None],dtype=torch.float32);cc=torch.tensor(c[ix],dtype=torch.float32);heads={}
 for kind in ('breakout','trend','reversion'):
  m=Head(kind);o=torch.load(source/f'{kind}_best.pt',map_location='cpu',weights_only=False);m.load_state_dict(o['model']);m.requires_grad_(False);m.eval();assert all(not parameter.requires_grad for parameter in m.parameters())
  with torch.no_grad():heads[kind]=torch.sigmoid(m(cc,tt,zz)).numpy().ravel()
 assert np.array_equal(t[ix][np.searchsorted(t[ix],t[tr])],t[tr])
 tr_ix=np.flatnonzero(tr[ix]);va_ix=np.flatnonzero(va[ix]);up_t=torch.tensor(up[ix,None]);expert_t=torch.tensor(heads['trend'][:,None]);expert_m=torch.tensor(heads['reversion'][:,None]);out=Path(out_override) if out_override else P/f'runs/fold{fold}_seed{seed}/budget{budget}';out.mkdir(parents=True,exist_ok=True);np.savez_compressed(out/'shared_predictions.npz',timestamp=t[ix],b=heads['breakout'],trend=heads['trend'],reversion=heads['reversion'],context=c[ix],up=up[ix],observed=obs[ix],hit=hit[ix]);finger=hashlib.sha256((str(fold)+str(seed)+str(budget)+json.dumps(sp,sort_keys=True)).encode())
 for name in ('breakout_best.pt','trend_best.pt','reversion_best.pt'):
  h=hashlib.sha256((source/name).read_bytes()).hexdigest();finger.update(h.encode())
 finger.update(hashlib.sha256((P/'gate_training.py').read_bytes()).digest());finger.update(hashlib.sha256((B/'RUN_MANIFEST.json').read_bytes()).digest());finger=finger.hexdigest();prediction={}
 for gate in ('affine','nonlinear'):
  for second in ('real','neutral'):
   torch.manual_seed(seed);m=Gate(gate);q=expert_m if second=='real' else torch.full_like(expert_m,.5)
   arrays=(cc,expert_t,q,up_t);training=tuple(x[tr_ix] for x in arrays);validation=tuple(x[va_ix] for x in arrays);key=gate+'_'+second;fit_resumable(m,training,validation,gate_loss,out/(key+'.pt'),fingerprint=finger+key,seed=seed,epochs=budget,patience=6 if budget<=50 else 20,interrupt_after_checkpoint=interrupt and gate=='affine' and second=='real');m.eval()
   with torch.no_grad():w=m(cc).numpy().ravel()
   prediction[key]=w*heads['trend']+(1-w)*(heads['reversion'] if second=='real' else .5)
   ca,cb=map(ms,sp['C']);cm=valid[ix]&obs[ix]&hit[ix]&(t[ix]>=ca)&(t[ix]+600200<cb);cal=calibrate(prediction[key][cm],up[ix][cm]);np.savez_compressed(out/(key+'_forecast.npz'),timestamp=t[ix],weight=w,direction=prediction[key],calibrated_direction=expit(cal['slope']*logit(np.clip(prediction[key],1e-12,1-1e-12))));(out/(key+'_calibration.json')).write_text(json.dumps(cal,indent=2));print('GATE_FINISHED',fold,seed,budget,key,flush=True)
