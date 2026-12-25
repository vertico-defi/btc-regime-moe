"""Guarded authentication and monthly causal feature construction for Phase 4A."""
import hashlib,json,os,time
from datetime import datetime
from pathlib import Path
import numpy as np
from inputs4a import ROOT,EX
from build_features4a import build_month
from l1_extract4a_v2 import valid_source_path

MONTHS=['2021-12']+[f'{y}-{m:02}' for y in range(2022,2026) for m in range(1,13)]
STOP=1767225600000

def sha(path):
 h=hashlib.sha256()
 with path.open('rb',buffering=0) as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()

def atomic(name,obj):
 p=ROOT/name;p.parent.mkdir(parents=True,mode=0o700,exist_ok=True);tmp=p.with_name(p.name+'.tmp')
 with tmp.open('w') as f:json.dump(obj,f,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 os.replace(tmp,p)

def status(**data):
 atomic('phase4a_status.json',data);print(json.dumps(data,allow_nan=False),flush=True)

def validate_extractions():
 # This checks private projection bytes and metadata only; it does not re-extract source rows.
 total=0;missing=0;refs=[]
 p1=EX/'gate_hierarchical_moe';manifest=p1/'RUN_MANIFEST.json';hashes=p1/'data/midpoint_hashes.json'
 if sha(manifest)!='f332fe6bb95e30f32314eaf6e15e6790a3883d88ef8574e8710ac0c361b062bf' or sha(hashes)!=json.loads(manifest.read_text())['files']['data/midpoint_hashes.json']:raise ValueError('midpoint manifest identity mismatch')
 expected_grid=json.loads(hashes.read_text())['months']
 original='78cb7a3a241d3b5d7aa3143ed95a41d37676ea2595317ac7b962fa91b1ddc2de'
 allowed={original,sha(ROOT/'phase4a_runner/src/l1_extract4a_v2.py')}
 for month in MONTHS:
  base=ROOT/'l1_projection';p=base/f'{month}.json';r=base/f'{month}.receipt.json';a=base/f'{month}.audit.json'
  if any(not x.is_file() or x.is_symlink() for x in (p,r,a)):raise ValueError('missing safe projection artifact '+month)
  d=json.loads(r.read_bytes());audit=json.loads(a.read_bytes());c=d['counts']
  if d['status']!='pass_month' or d['month']!=month or d['extractor_sha256'] not in allowed or d['independent_snapshots']<32 or audit['status']!='pass_additional_sample' or audit['month']!=month:raise ValueError('extraction receipt mismatch '+month)
  if sha(p)!=d['projection_sha256'] or list(valid_source_path(month)[1])!=d['source_identity'] or d['grid_month_sha256']!=expected_grid[month]['sha256']:raise ValueError('source, grid or projection identity mismatch '+month)
  if c['valid']!=c['midpoint_equal'] or c['invalid']!=c['midpoint_both_missing'] or c['midpoint_mismatch']!=0:raise ValueError('midpoint reconciliation mismatch '+month)
  if audit['invalid_candidates'] and audit['independent_invalid_examples']<min(32,audit['invalid_candidates']):raise ValueError('insufficient invalid-source checks '+month)
  total+=c['valid'];missing+=c['invalid'];refs.append({'month':month,'receipt_sha256':sha(r),'audit_sha256':sha(a),'projection_sha256':d['projection_sha256']})
 if total!=2139054:raise ValueError('extraction count changed')
 result={'status':'authenticated','months':len(refs),'valid':total,'invalid':missing,'matched_midpoints':total,'mismatches':0,'months_receipts':refs}
 atomic('extraction_authentication.json',result);return result

def npz_atomic(path,data):
 path.parent.mkdir(parents=True,mode=0o700,exist_ok=True);temp=path.with_name(path.stem+'.tmp.npz')
 with temp.open('wb') as f:np.savez_compressed(f,**data);f.flush();os.fsync(f.fileno())
 os.replace(temp,path)

def ms(value):return int(datetime.fromisoformat(value.replace('Z','+00:00')).timestamp()*1000)

def run():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('feature stage requires resource guard')
 start=time.monotonic();ex=validate_extractions();status(phase='features',stage='sources_authenticated',months=49,valid_observations=ex['valid'])
 p2=EX/'gate_hierarchical_moe_phase2_20261221T095433Z';path=p2/'data/development_features.npz'
 if sha(path)!='a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff':raise ValueError('original feature identity mismatch')
 with np.load(path,allow_pickle=False) as z: f={k:z[k] for k in ('timestamp','log_v','T','Z','J','R','I','D')}
 t=f['timestamp'];n=len(t)
 if t.dtype!=np.int64 or not len(t) or np.any(np.diff(t)<=0) or t[-1]>=STOP:raise ValueError('invalid P2 feature clock')
 if any(np.asarray(f[k]).shape!=(n,) or not np.isfinite(f[k]).all() for k in f if k!='timestamp'):raise ValueError('invalid original feature values')
 cfg=p2/'CONFIG_FROZEN.json';head=p2/'HEAD_FIT_CONFIG.json';cfg0=json.loads(cfg.read_text())
 if sha(cfg)!='dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5' or sha(head)!=cfg0['artifact_sha256']['HEAD_FIT_CONFIG.json']:raise ValueError('P2 transform configuration mismatch')
 refs=json.loads(head.read_text())['dependencies']['transform_hashes'];transforms={}
 for fold in (1,2,3):
  p=EX/f'gate_hierarchical_moe/runs/phase1/fold{fold}_seed42/transforms.json'
  if sha(p)!=refs[f'fold{fold}_seed42']:raise ValueError('transform hash mismatch')
  d=json.loads(p.read_text());mean=np.asarray(d['mean'],dtype=np.float64);sd=np.asarray(d['std'],dtype=np.float64)
  if mean.shape!=(3,) or sd.shape!=(3,) or not np.isfinite(mean).all() or not np.isfinite(sd).all() or (sd<=0).any():raise ValueError('bad P transform')
  transforms[fold]=(mean,sd)
 split=EX/'gate_hierarchical_moe/split_manifest.json'
 if sha(split)!='cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f':raise ValueError('split identity mismatch')
 folds=json.loads(split.read_text())['folds'];counts={str(i):{k:0 for k in ('A','B','C','E')} for i in (1,2,3)};monthly=[]
 code={name:sha(ROOT/'phase4a_runner/src'/name) for name in ('feature_stage4a.py','build_features4a.py','features4a.py','support4a.py')}
 for i,month in enumerate(MONTHS):
  before=time.monotonic();prev=MONTHS[i-1] if i else None
  data,meta=build_month(month,t,prev);sel=data['selected_timestamp'];positions=np.searchsorted(t,sel)
  if np.any(positions>=n) or not np.array_equal(t[positions],sel):raise ValueError('unmatched original feature key')
  for fold,(mean,sd) in transforms.items():
   ctx=(np.column_stack((f['log_v'][positions],np.abs(f['T'][positions]),np.abs(f['Z'][positions])))-mean)/np.maximum(sd,1e-8)
   h=np.column_stack((ctx,f['I'][positions],f['D'][positions]));x=np.column_stack((f['T'][positions],f['Z'][positions],f['J'][positions],f['R'][positions],h))
   if h.shape!=(len(sel),5) or x.shape!=(len(sel),9) or not np.isfinite(x).all():raise ValueError('original feature construction failure')
   data[f'h_fold{fold}']=h;data[f'X_fold{fold}']=x
   for block in ('A','B','C','E'):
    lo,hi=map(ms,folds[fold-1][block]);counts[str(fold)][block]+=int(np.count_nonzero((sel>=lo)&(sel<hi)))
  target=ROOT/'features'/f'{month}.npz';receipt=ROOT/'features'/f'{month}.json';fingerprint={'projection':meta['projection_sha256'],'prior':meta['previous_projection_sha256'],'original_features':sha(path) if i==0 else 'a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff','code':code}
  if receipt.exists():
   d=json.loads(receipt.read_text())
   if d['fingerprint']!=fingerprint or not target.exists() or sha(target)!=d['sha256']:raise ValueError('feature receipt mismatch '+month)
  else:
   npz_atomic(target,data);d={'status':'pass','month':month,'fingerprint':fingerprint,'sha256':sha(target),'clock_rows':meta['clock_rows'],'common_rows':meta['common_rows']};atomic(f'features/{month}.json',d)
  monthly.append({'month':month,'common_rows':meta['common_rows'],'sha256':d['sha256']})
  elapsed=time.monotonic()-start;status(phase='features',months_completed=i+1,months_total=49,current_month=month,common_rows=sum(v['common_rows'] for v in monthly),elapsed_s=round(elapsed,2),estimated_remaining_s=round(elapsed/(i+1)*(48-i)),last_month_s=round(time.monotonic()-before,2))
 output={'status':'provisional_features_constructed','clock_note':'Counts are common eligible timestamps before supervised purges, not observed-hit training counts.','fold_common_counts':counts,'monthly':monthly,'widths':{'X0':[9,5],'X1':[17,13],'X2':[17,21],'X3':[25,21]},'limitations':['Training-only scalers, source parity, supervised class support, design freeze and end-to-end pipeline remain unverified.']}
 atomic('feature_summary.json',output);return output
