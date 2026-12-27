"""Full 2025 Phase 1E direction reconciliation against authenticated features."""
import hashlib,json,os,sys,zipfile
from pathlib import Path
import numpy as np
from scipy.special import expit,logit
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent;sys.path.insert(0,str(HERE));from regime1e import Models
A=EX/'gate_hierarchical_moe_phase4a_20261224T143203Z';E=EX/'gate_hierarchical_moe_phase1e_20261219T191902Z';STOP=1767225600000;START=1735689600000
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()
def readj(p):return json.loads(p.read_text())
def main():
 design=A/'DESIGN_FROZEN.json';transform=EX/'gate_hierarchical_moe/runs/phase1/fold3_seed42/transforms.json'
 if sha(design)!='4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37' or sha(transform)!='26301197e63d40bee25025f2ff5f834ac23a988b935d976ff522b81de38505a2':raise ValueError('feature source identity')
 d=readj(design);tr=readj(transform);model=Models();source=E/'data/fold3_direction.npz'
 with zipfile.ZipFile(source) as z:
  if set(z.namelist())!={'timestamp.npy','T.npy','Z.npy','vol.npy','D.npy','low.npy','raw.npy','calibrated.npy'}:raise ValueError('unexpected 1E archive members')
 with np.load(source,allow_pickle=False) as z:
  all_t=z['timestamp']
  if len(all_t)!=522725 or np.any(all_t<START) or np.any(all_t>=STOP) or np.any(np.diff(all_t)<=0):raise ValueError('unbounded 1E clock')
  saved_raw=z['raw'];saved_cal=z['calibrated'];saved_vol=z['vol']
  if any(z[name].shape!=(len(all_t),) for name in ('T','Z','D','low')):raise ValueError('unbound 1E ancillary arrays')
 if saved_raw.shape!=(len(all_t),5) or saved_cal.shape!=(len(all_t),5) or not np.isfinite(saved_raw).all() or not np.isfinite(saved_cal).all() or not np.isfinite(saved_vol).all():raise ValueError('direction schema')
 count=0;worst_raw=worst_cal=0.;mismatch=0;mask_mismatch=0;last=START-1
 for month in range(1,13):
  key=f'2025-{month:02d}';path=A/'features'/f'{key}.npz'
  with np.load(path,allow_pickle=False) as z:
   t=z['selected_timestamp']
   if len(t)==0 or t[0]<=last or np.any(t<START) or np.any(t>=STOP) or np.any(np.diff(t)<=0):raise ValueError('unbounded feature clock')
   X=z['X_fold3']
  if sha(path)!=d['feature_months'][key] or X.shape!=(len(t),9) or not np.isfinite(X).all():raise ValueError('feature binding')
  last=int(t[-1])
  loc=np.searchsorted(all_t,t)
  if np.any(loc>=len(all_t)) or not np.array_equal(all_t[loc],t):raise ValueError('direction clock join')
  T=X[:,0];Z=X[:,1];vol=np.exp(X[:,4]*float(tr['std'][0])+float(tr['mean'][0]));lo=vol<=model.median;mask_mismatch+=int(np.count_nonzero(lo!=(saved_vol[loc]<=model.median)));product=T*Z;D=product>0;S=product<0;g=model.gains
  raw=np.column_stack((expit(g['trend_all']*T),expit(np.where(D,g['trend_disagree']*T,np.where(S,g['trend_agree']*T,0.))),expit(np.where(D,np.where(lo,g['trend_disagree_low'],g['trend_disagree_high'])*T,np.where(S,np.where(lo,g['trend_agree_low'],g['trend_agree_high'])*T,0.))),expit(g['Q_displacement_continuation']*Z),np.full(len(t),.5)))
  raw[:,4]=np.where(D,raw[:,3],.5);cal=np.empty_like(raw)
  for j,name in enumerate(('P0','P1','P2','Q')):
   cal[:,j]=expit(float(model.cal[name]['slope'])*logit(np.clip(raw[:,j],1e-12,1-1e-12)));cal[raw[:,j]==.5,j]=.5
  cal[:,4]=np.where(D,cal[:,3],.5);worst_raw=max(worst_raw,float(np.max(abs(raw-saved_raw[loc]))));worst_cal=max(worst_cal,float(np.max(abs(cal-saved_cal[loc]))))
  for actual,reference in ((raw,saved_raw[loc]),(cal,saved_cal[loc])):mismatch+=int(np.count_nonzero(np.where(actual>=.55,1,np.where(actual<=.45,-1,0))!=np.where(reference>=.55,1,np.where(reference<=.45,-1,0))))
  count+=len(t);print(json.dumps({'stage':'1e_full_clock','month':key,'rows':count,'call_mismatches':mismatch,'volatility_mask_mismatches':mask_mismatch}),flush=True)
 if count!=len(all_t) or worst_raw>1e-12 or worst_cal>1e-12 or mismatch or mask_mismatch:raise ValueError(f'1E full-clock mismatch {count} {worst_raw} {worst_cal} {mismatch} {mask_mismatch}')
 value={'status':'pass_1e_full_clock_formula_reconciliation','rows':count,'max_abs_raw':worst_raw,'max_abs_calibrated':worst_cal,'direction_call_mismatches':mismatch,'volatility_mask_mismatches':mask_mismatch,'adapter_sha256':sha(HERE/'regime1e.py'),'source_sha256_after_clock_check':sha(source),'scope':'All 2025 direction predictions reconstructed from authenticated Phase 4A features and frozen 1E parameters.','limitations':['Vectorized formula reconciliation; scalar live adapter was checked separately at sampled inputs.','Does not certify breakout, account paths, alias merging or live operation.']};out=ROOT/'receipts/PARTIAL_1E_FULL_CLOCK.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(value,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({k:v for k,v in value.items() if k!='limitations'}),flush=True)
if __name__=='__main__':main()
