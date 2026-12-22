"""Bounded read-only Phase 3A input and inherited U verification; no fitting."""
import hashlib,io,json,os,zipfile
from pathlib import Path
import numpy as np,pandas as pd
from scipy.special import expit
from inputs_f_reference import Prefix
from clock import make_parts,supervised_mask
P=Path(__file__).resolve().parent.parent;ROOT=P.parents[1];A=ROOT/'experiments/gate_hierarchical_moe';B=ROOT/'experiments/gate_hierarchical_moe_phase2_20261221T095433Z';E=ROOT/'experiments/gate_hierarchical_moe_phase1e_20261219T191902Z';BASE=1625097600000;STOP=1767225600000;STEP=60000;N=(STOP-BASE)//STEP
EXPECTED={A/'RUN_MANIFEST.json':'f332fe6bb95e30f32314eaf6e15e6790a3883d88ef8574e8710ac0c361b062bf',A/'split_manifest.json':'cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f',B/'phase2_strategy_gate_review_small.zip':'1307e14d7c547de47a3f93cfe73d5c083db078fb6951003e39e89e4eb89f4b48',B/'CONFIG_FROZEN.json':'dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5',B/'data/development_features.npz':'a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff',B/'data/training_labels.npz':'4da678aa0bc328e841332ca6979ed0a106ef953bb51441e137d66c6e0f65fcd9'}
DATA={'features.csv':'9e0c21e07731e04d7cce35d684557920f71a6e4dc5c4609434004449d639580d','phase0_corrected.csv':'8e98702db26f364985e5d0ac5999c1dd8ee40a229e95f95a7df61834184670d4'}
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 return h.hexdigest()
def prefix(name):
 # Read only timestamp column, through the exact final 2025 row boundary.
 with (A/'data'/name).open('rb',buffering=0) as f:
  bound=Prefix(f,N+1)
  with io.BufferedReader(bound,buffer_size=262144) as b:d=pd.read_csv(b,usecols=['decision_utc_ms'])
  assert bound.left==0 and bound.sha.hexdigest()==DATA[name],name
 t=d.decision_utc_ms.to_numpy();assert t.dtype==np.int64 and len(t)==N and t[0]==BASE and t[-1]==STOP-STEP and np.all(np.diff(t)==STEP)
 return {'sha256':DATA[name],'rows':len(t),'bytes':bound.size,'exclusive_stop_ms':STOP}
def grid():
 p=A/'data/midpoint_hashes.json';manifest=json.loads((A/'RUN_MANIFEST.json').read_text());assert sha(p)==manifest['files']['data/midpoint_hashes.json'];meta=json.loads(p.read_text());offset=0;rows=[];source=ROOT/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat'
 with source.open('rb',buffering=0) as f:
  for month,item in meta['months'].items():
   if month>'2025-12':break
   size=item['bytes']
   if month>='2021-12':
    f.seek(offset);h=hashlib.sha256();left=size
    while left:
     b=f.read(min(4194304,left));assert b;left-=len(b);h.update(b)
    assert h.hexdigest()==item['sha256'],month;rows.append({'month':month,'bytes':size,'sha256':h.hexdigest()});print('GRID_VERIFIED',month,flush=True)
   offset+=size
 assert len(rows)==49 and rows[0]['month']=='2021-12' and rows[-1]['month']=='2025-12'
 return rows

def main():
 for p,h in EXPECTED.items():assert sha(p)==h,p.name
 cfg=json.loads((B/'CONFIG_FROZEN.json').read_text());bad=[]
 for name,h in cfg['code_sha256'].items():
  p=B/'code'/name
  if not p.is_file() or sha(p)!=h:bad.append(name)
 assert not bad,('P2 frozen code mismatch',bad)
 with zipfile.ZipFile(B/'phase2_strategy_gate_review_small.zip') as z:
  m=json.loads(z.read('MANIFEST.json'));names=z.namelist();assert z.testzip() is None and len(m)==249 and len(names)==250 and len(set(names))==len(names) and set(names)-{'MANIFEST.json'}=={x['path'] for x in m}
  for x in m:
   data=z.read(x['path']);assert len(data)==x['bytes'] and hashlib.sha256(data).hexdigest()==x['sha256'],x['path']
 ec=json.loads((B/'review/EVALUATION_COMMIT.json').read_text());assert ec['status']=='pass' and ec['config_sha256']==EXPECTED[B/'CONFIG_FROZEN.json'] and len(ec['sha256'])==17
 for name,h in ec['sha256'].items():assert sha(B/'review'/name)==h,name
 prefixes={n:prefix(n) for n in DATA};g=grid();oldgrid=json.loads((B/'review/input_verification.json').read_text());assert oldgrid['grid_months']==g and oldgrid['grid_2026_bytes_read'] is False
 with np.load(B/'data/development_features.npz',allow_pickle=False) as z:feature={k:z[k] for k in ('timestamp','log_v','T','Z','J','R','I','D')}
 with np.load(B/'data/training_labels.npz',allow_pickle=False) as z:labels={k:z[k] for k in ('timestamp','label_observed','outcome')}
 ft=feature['timestamp'];lt=labels['timestamp'];assert len(ft)==2040251 and len(lt)==1517476 and ft.dtype==lt.dtype==np.int64 and np.all(np.diff(ft)>0) and np.all(np.diff(lt)>0);idx=np.searchsorted(ft,lt);assert np.all(idx<len(ft)) and np.array_equal(ft[idx],lt)
 split=json.loads((A/'split_manifest.json').read_text());expected=[[35907,6731,8467,567,4893],[68611,3837,2213,1286,2321],[83509,14312,8729,504,7237]];counts=[];streams=[];fconf=json.loads((B/'FORECAST_CONFIG.json').read_text());stream_receipt=json.loads((B/'review/E_stream_verification.json').read_text());assert sha(B/'E_STREAM_CONFIG.json')==stream_receipt['config_sha256'];headconf=json.loads((B/'HEAD_FIT_CONFIG.json').read_text());
 for fold in (1,2,3):
  parts=make_parts(split['folds'][fold-1]);row=[]
  for part in ('A_fit','A_validation','B_fit','B_validation','C'):
   chosen=np.flatnonzero(supervised_mask(lt,*parts[part]));ob=labels['label_observed'][chosen];y=labels['outcome'][chosen];row.append(int((ob&np.isin(y,[1,2])).sum()))
  assert row==expected[fold-1],(fold,row);counts.append({'fold':fold,'hit_counts':row})
  headpath=B/f'heads/fold{fold}.json';assert sha(headpath)==fconf['heads_sha256'][str(fold)];head=json.loads(headpath.read_text());u=head['direct'];ff=B/f'data/fold{fold}_forecasts.npz';frec=json.loads((B/'review/forecast_preparation.json').read_text())['records'][fold-1];assert sha(ff)==frec['forecast_sha256']
  with np.load(ff,allow_pickle=False) as z:t=z['timestamp'];h=z['h'];pu=z['pU']
  ix=np.searchsorted(ft,t);assert np.all(ix<len(ft)) and np.array_equal(ft[ix],t);raw=np.column_stack((feature['T'][ix],feature['Z'][ix],feature['J'][ix],feature['R'][ix],h));x=(raw-np.asarray(u['mean']))/np.asarray(u['scale']);x[:,np.asarray(u['constant'],dtype=bool)]=0.;w=np.asarray(u['coefficients']);reconstructed=expit(w[0]+x@w[1:]);err=float(np.max(np.abs(reconstructed-pu)));assert err<=2e-13
  for level in (.45,.5,.55):assert np.array_equal(np.sign(reconstructed-level),np.sign(pu-level)),(fold,level)
  c0,c1=parts['C'];assert np.any((t>=c0)&(t<c1));
  for seed in (42,43,44):
   sr=[r for r in stream_receipt['records'] if (r['fold'],r['seed'])==(fold,seed)];assert len(sr)==1;sp=B/f'data/fold{fold}_seed{seed}_streams.npz';assert sha(sp)==sr[0]['stream_sha256'];original=E/f'data/fold{fold}_seed{seed}_breakout.npz';key=original.relative_to(ROOT).as_posix();provenance=json.loads((ROOT/'experiments/gate_hierarchical_moe_phase1f_20261220T173246Z/review/provenance.json').read_text());assert sha(original)==provenance['sources'][key]
   with np.load(sp,allow_pickle=False) as z,np.load(original,allow_pickle=False) as br:
    st=z['timestamp'];b=z['B'];u0=z['p_U'];assert np.array_equal(st,br['timestamp']) and np.array_equal(b,br['calibrated'].astype(float));p=np.searchsorted(t,st);assert np.all(p<len(t)) and np.array_equal(t[p],st) and np.array_equal(pu[p],u0) and len(st)==[516535,506530,522725][fold-1]
   tr=A/f'runs/phase1/fold{fold}_seed{seed}/transforms.json';assert sha(tr)==headconf['dependencies']['transform_hashes'][f'fold{fold}_seed{seed}'];cut=float(json.loads(tr.read_text())['training_hit_prevalence']);cal=B/f'calibration/fold{fold}_seed{seed}_U.json';assert sha(cal)==cfg['artifact_sha256'][cal.relative_to(B).as_posix()];cc=json.loads(cal.read_text());assert cc['arm']=='U' and cc['trading_uses_calibration'] is False
   streams.append({'fold':fold,'seed':seed,'E_rows':len(st),'cutoff':cut,'stream_sha256':sr[0]['stream_sha256'],'U_reconstruction_max_abs':err,'C_calibration_verified':True});print('STREAM_VERIFIED',fold,seed,len(st),flush=True)
 out={'status':'pass','phase2_archive_members':249,'phase2_evaluation_outputs':17,'phase2_frozen_code_files':len(cfg['code_sha256']),'prefixes':prefixes,'grid_months':g,'training_part_counts':counts,'streams':streams,'no_reserved_quote_or_label_access':True};tmp=P/'review/preflight.tmp';tmp.write_text(json.dumps(out,indent=2)+'\n');os.replace(tmp,P/'review/preflight.json');print('PREFLIGHT_PASS',flush=True)
if __name__=='__main__':main()
