"""Frozen Phase 1E forecast construction; no E outcomes enter decisions."""
from pathlib import Path
import sys,hashlib,json,zipfile,os
import numpy as np,pandas as pd,torch
from scipy.special import expit,logit
P=Path(__file__).resolve().parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';B=ROOT/'experiments/gate_hierarchical_moe_phase1b_20261219';D=ROOT/'experiments/gate_hierarchical_moe_phase1d_20261219T175034Z';C=ROOT/'experiments/gate_hierarchical_moe_phase1c_20261219T170338Z';sys.path.insert(1,str(A));from features import feature_chunk;from phase1_models import Head,calibrate
BASE=1625097600000;PURGE=600200;ARMS=('P0','P1','P2','Q','QD')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for x in iter(lambda:f.read(4*1024*1024),b''):h.update(x)
 return h.hexdigest()
def ms(v):return int(pd.Timestamp(v).timestamp()*1000)
def atomic(path,obj):
 tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(obj,indent=2));os.replace(tmp,path)
def validate_inputs():
 zpath=D/'phase1d_diagnostic_review.zip';assert sha(zpath)=='ff19e1e4fd78b9b089ec6e3d3ce82f103190b69bddaf8df0615705061e11231c'
 with zipfile.ZipFile(zpath) as z:
  assert z.testzip() is None
  for row in json.loads(z.read('MANIFEST.json')):
   assert hashlib.sha256(z.read(row['path'])).hexdigest()==row['sha256'];assert sha(D/row['path'])==row['sha256']
 cfg=json.loads((D/'CONFIG_FROZEN.json').read_text());m=json.loads((B/'RUN_MANIFEST.json').read_text());old=json.loads((A/'RUN_MANIFEST.json').read_text());assert sha(A/'RUN_MANIFEST.json')==m['files'][str(A/'RUN_MANIFEST.json')]
 for name,expected in cfg['inputs'].items():assert sha(Path(name))==expected==m['files'][name]
 for name in ('features.py','phase1_models.py','simulator.py','decimal_midpoint.py','data/midpoint_hashes.json'):
  assert sha(A/name)==old['files'][name],name
 assert sha(C/'CONFIG_FROZEN.json')==cfg['phase1c_config_sha256'];assert sha(C/'SPLITS.json')==cfg['phase1c_splits_sha256'];phase1c=json.loads((C/'CONFIG_FROZEN.json').read_text());assert sha(B/'RUN_MANIFEST.json')==phase1c['phase1b_manifest_sha256'];return cfg,m

def directions(T,Z,vol,coef,median):
 prod=T*Z;D=prod>0;S=prod<0;lo=vol<=median;g=lambda k:float(coef.loc[k,'gain']);p0=expit(g('trend_all')*T);p1=expit(np.where(D,g('trend_disagree')*T,np.where(S,g('trend_agree')*T,0.)));p2=expit(np.where(D,np.where(lo,g('trend_disagree_low'),g('trend_disagree_high'))*T,np.where(S,np.where(lo,g('trend_agree_low'),g('trend_agree_high'))*T,0.)));q=expit(g('Q_displacement_continuation')*Z);qd=np.where(D,q,.5);assert np.all((p1[~D]==.5)&(p2[~D]==.5)) and np.array_equal(qd[D],q[D]);assert np.all((p2[D]-.5)*(q[D]-.5)>=0);return np.column_stack((p0,p1,p2,q,qd))

def prepare():
 cfg,manifest=validate_inputs();spec=json.loads((A/'split_manifest.json').read_text());csp=json.loads((C/'SPLITS.json').read_text());thresholds=cfg['thresholds'];coeff=pd.read_csv(D/'results/coefficients.csv');torch.set_num_threads(1);out=P/'data';out.mkdir(exist_ok=True)
 # Stop reading at 2026-01-01. No 2026 observation is included.
 end=ms('2026-01-01T00:00:00Z');n=(end-BASE)//60000;d=pd.read_csv(A/'data/phase0_corrected.csv',nrows=int(n));v=pd.read_csv(A/'data/features.csv',nrows=int(n));t=d.decision_utc_ms.to_numpy('int64');assert len(t)==n and np.array_equal(t,v.decision_utc_ms) and t[-1]<end
 valid=d.eligible_at_t.to_numpy(bool)&np.isfinite(v.trend)&np.isfinite(v.z)&np.isfinite(v.log_vol);grid=np.memmap(ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64');torch.set_grad_enabled(False);allchecks=[];v_calls=0;v_correct=0;v_q_remaining_correct=0;v_total=0;v_ties=0
 for fold in (1,2,3):
  sp=spec['folds'][fold-1];cp=csp[fold-1];ca,cb=map(ms,sp['C']);ea,eb=map(ms,sp['E']);va,vb=map(ms,cp['V']);assert cb==ea and eb<=end;median=float(thresholds[str(fold)]);co=coeff[coeff.fold==fold].set_index('model');assert float(co.loc['trend_agree','gain'])==0 and float(co.loc['trend_agree_low','gain'])==0 and float(co.loc['trend_agree_high','gain'])==0 and abs(float(co.loc['U_trend_plus_reversion','g']))<1e-12
  scope=valid&(((t>=ca)&(t<cb))|((t>=ea)&(t<eb))|((t>=va)&(t<vb)));ix=np.flatnonzero(scope);T=v.trend.to_numpy()[ix];Z=v.z.to_numpy()[ix];stored=v.log_vol.to_numpy()[ix];vol=np.empty(len(ix));maximum=np.zeros(3)
  for j in range(0,len(ix),8192):
   sel=ix[j:j+8192];slots=(t[sel]-BASE)//100;raw=feature_chunk(grid,slots,np.ones(len(sel),bool));actual=np.column_stack((v.log_vol.to_numpy()[sel],v.trend.to_numpy()[sel],v.z.to_numpy()[sel]));err=np.max(abs(raw-actual),axis=0);maximum=np.maximum(maximum,err);assert np.allclose(raw,actual,atol=1e-10,rtol=1e-11);points=slots[:,None]-600*np.arange(30,-1,-1)[None,:];vol[j:j+len(sel)]=np.diff(np.log(np.asarray(grid[points])),axis=1).std(axis=1,ddof=0)
  assert np.all(np.isfinite(vol));pdirections=directions(T,Z,vol,co,median);st=t[ix];vsel=(st>=va)&(st<vb)&(st+PURGE<vb)&d.label_observed.to_numpy(bool)[ix]&np.isin(d.outcome.to_numpy()[ix],[1,2]);yy=(d.outcome.to_numpy()[ix][vsel]==1).astype(float);reference=pd.read_csv(D/'results/scores.csv');check={}
  for j,name in enumerate(('P0','P1','P2','Q')):
   pp=pdirections[vsel,j];loss=float(np.mean(-yy*np.log(np.clip(pp,1e-12,1))-(1-yy)*np.log(np.clip(1-pp,1e-12,1))));expected=float(reference[(reference.fold==fold)&(reference.model==name)].log_loss.iloc[0]);assert abs(loss-expected)<1e-12,(fold,name,loss,expected);check[name]=loss
  assert int((pdirections[vsel,1]==.5).sum())==int(reference[(reference.fold==fold)&(reference.model=='P1')].ties.iloc[0]);vp=pdirections[vsel];calls=vp[:,2]!=.5;v_calls+=int(calls.sum());v_correct+=int(((vp[calls,2]>.5)==yy[calls]).sum());v_q_remaining_correct+=int(((vp[~calls,3]>.5)==yy[~calls]).sum());v_total+=len(yy);v_ties+=int((~calls).sum());us=co.loc['U_trend_plus_reversion'];assert np.allclose(expit(float(us['h'])*T-float(us['g'])*Z),pdirections[:,0],atol=1e-12)
  Cmask=(st>=ca)&(st+PURGE<cb)&d.label_observed.to_numpy(bool)[ix]&np.isin(d.outcome.to_numpy()[ix],[1,2]);yt=(d.outcome.to_numpy()[ix][Cmask]==1).astype(float);assert Cmask.any() and len(np.unique(yt))==2
  calibrators=[]
  for j in range(4):calibrators.append(calibrate(pdirections[Cmask,j],yt,intercept=False,penalty=1e-4))
  caldir=np.empty_like(pdirections)
  for j in range(4):
   cal=calibrators[j];caldir[:,j]=expit(cal['slope']*logit(np.clip(pdirections[:,j],1e-12,1-1e-12)));caldir[pdirections[:,j]==.5,j]=.5
  Dmask=T*Z>0;caldir[:,4]=np.where(Dmask,caldir[:,3],.5);assert np.array_equal(caldir[Dmask,4],caldir[Dmask,3]);assert np.all((caldir[Dmask,2]-.5)*(caldir[Dmask,3]-.5)>=0)
  ekeep=(st>=ea)&(st<eb);np.savez_compressed(out/f'fold{fold}_direction.npz',timestamp=st[ekeep],T=T[ekeep],Z=Z[ekeep],vol=vol[ekeep],D=Dmask[ekeep],low=(vol[ekeep]<=median),raw=pdirections[ekeep],calibrated=caldir[ekeep]);atomic(out/f'fold{fold}_calibration.json',{'fold':fold,'C_hits':int(Cmask.sum()),'calibrators':dict(zip(ARMS[:4],calibrators)),'QD':'inherits Q in D; neutral elsewhere','V_direction_reference':check,'feature_max_abs':maximum.tolist()})
  prevalences=[]
  for seed in (42,43,44):
   path=A/f'runs/phase1/fold{fold}_seed{seed}';transform=json.loads((path/'transforms.json').read_text());prevalences.append(transform['training_hit_prevalence']);head=Head('breakout');checkpoint=path/'breakout_best.pt';assert sha(checkpoint)==manifest['files'][str(checkpoint)];head.load_state_dict(torch.load(checkpoint,map_location='cpu',weights_only=False)['model']);head.eval();ctx=np.column_stack((stored,np.abs(T),np.abs(Z)));ctx=(ctx-np.array(transform['mean']))/np.array(transform['std']);raw_b=torch.sigmoid(head(torch.tensor(ctx,dtype=torch.float32),torch.tensor(T[:,None],dtype=torch.float32),torch.tensor(Z[:,None],dtype=torch.float32))).numpy().ravel();prior=np.load(path/'predictions_e.npz');assert np.array_equal(prior['timestamp'],st[ekeep]);err=float(np.max(abs(prior['b']-raw_b[ekeep])));assert err<=1e-7,(fold,seed,err)
   shared=np.load(B/f'runs/fold{fold}_seed{seed}/budget50/shared_predictions.npz');positions=np.searchsorted(shared['timestamp'],st);assert np.array_equal(shared['timestamp'][positions],st);err2=float(np.max(abs(shared['b'][positions]-raw_b)));assert err2<=1e-7,(fold,seed,err2)
   bc=transform['breakout_calibration'];ebraw=raw_b[ekeep];ebcal=expit(bc['slope']*logit(np.clip(ebraw,1e-12,1-1e-12))+bc['intercept']);np.savez_compressed(out/f'fold{fold}_seed{seed}_breakout.npz',timestamp=st[ekeep],raw=ebraw,calibrated=ebcal);allchecks.append({'fold':fold,'seed':seed,'E_rows':int(ekeep.sum()),'C_E_V_rows':len(ix),'feature_max_abs':maximum.tolist(),'baseline_E_max_abs':err,'baseline_shared_C_E_V_max_abs':err2,'B_min':transform['training_hit_prevalence']});print('PREPARED',fold,seed,'E',int(ekeep.sum()),'C_hits',int(Cmask.sum()),flush=True)
  assert len(set(prevalences))==1,(fold,prevalences)
 assert (v_total,v_calls,v_correct,v_ties,v_q_remaining_correct)==(24880,18461,11502,6419,3745),(v_total,v_calls,v_correct,v_ties,v_q_remaining_correct);atomic(out/'preparation_checks.json',{'status':'pass','V_reference':{'hits':v_total,'P2_non_neutral':v_calls,'P2_correct':v_correct,'P2_ties':v_ties,'Q_correct_on_remaining':v_q_remaining_correct},'checks':allchecks,'features':'C/E/V evaluated on all eligible origins; original stored gap rules','labels_not_in_forecast_files':True});print('PREPARATION_COMPLETE',flush=True)
if __name__=='__main__':prepare()
