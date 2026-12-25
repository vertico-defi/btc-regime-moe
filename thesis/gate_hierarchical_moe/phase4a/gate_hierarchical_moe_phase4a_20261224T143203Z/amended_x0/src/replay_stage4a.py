"""Restartable canonical annual replay stage; requires a verified integrated pilot."""
import hashlib,json,os,time
from datetime import datetime,timezone
import numpy as np
from inputs4a import ROOT,EX
from feature_stage4a import sha,atomic
from training4a import design
from inference4a import KEYS
from grid4a import Grid
from decimal4a import DecimalMidpoint
from replay4a import account
from store4a import commit,commit_cell,verify,_safe


def time_ms(year):return int(datetime(year,1,1,tzinfo=timezone.utc).timestamp()*1000)

def prior_control(fold,seed,arm,screen):
 c=EX/'gate_hierarchical_moe_phase3c_20261223T181655Z';science=c/'SCIENCE_COMPLETE.json'
 if sha(science)!='688f7c3d07bdf76b8e91020f4d8eab18e6ae45de7730492a60e58d0e342e825d':raise ValueError('Phase 3C science identity')
 key=f'fold{fold}_seed{seed}';cell=c/f'cells/{key}/CELL.json';s=json.loads(science.read_text())
 if sha(cell)!=s['files'][f'cells/{key}/CELL.json']:raise ValueError('Phase 3C cell identity')
 policy=f'{arm}@{screen}';rel=f'receipts/{policy}.json';receipt=c/f'cells/{key}'/rel
 if sha(receipt)!=json.loads(cell.read_text())['files'][rel]:raise ValueError('prior policy receipt identity')
 r=json.loads(receipt.read_text())
 if (r['fold'],r['seed'],r['policy'])!=(fold,seed,policy):raise ValueError('prior policy key')
 if r['source']=='verified_reuse':path=EX/f'gate_hierarchical_moe_phase3a_20261221T222741Z/runs/{key}/{arm}'
 elif r['source']=='new':path=c/f'cells/{key}/accounts/{policy}'
 else:raise ValueError('unknown prior account source')
 if sha(path/'COMMIT.json')!=r['receipt']:raise ValueError('prior account receipt identity')
 return path

def cutoff(fold,seed):
 p2=EX/'gate_hierarchical_moe_phase2_20261221T095433Z';cfg=p2/'CONFIG_FROZEN.json';head=p2/'HEAD_FIT_CONFIG.json'
 if sha(cfg)!='dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5' or sha(head)!=json.loads(cfg.read_text())['artifact_sha256']['HEAD_FIT_CONFIG.json']:raise ValueError('prior threshold configuration')
 p=EX/f'gate_hierarchical_moe/runs/phase1/fold{fold}_seed{seed}/transforms.json';key=f'fold{fold}_seed{seed}'
 if sha(p)!=json.loads(head.read_text())['dependencies']['transform_hashes'][key]:raise ValueError('prior threshold transform')
 value=float(json.loads(p.read_text())['training_hit_prevalence'])
 if not 0<value<1:raise ValueError('invalid native threshold')
 return value

def run_cell(fold,seed):
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('production replay requires guard')
 _,dh=design();cfg=ROOT/'CONFIG_FROZEN.json';pilot=ROOT/'pilot/INTEGRATED_VERIFIED.json'
 if not cfg.is_file() or not pilot.is_file():raise RuntimeError('production requires integrated pilot and configuration')
 c=json.loads(cfg.read_text());pil=json.loads(pilot.read_text())
 if c.get('design_sha256')!=dh or c.get('pilot_sha256')!=sha(pilot) or pil.get('status')!='pass':raise ValueError('pilot or configuration identity')
 root=ROOT/f'forecasts/fold{fold}_seed{seed}';mark=json.loads((root/'COMMIT.json').read_text());source=root/'E.npz'
 if mark.get('status')!='pass' or mark['spec']['design_sha256']!=dh or sha(source)!=mark['E_sha256'] or mark['E_labels_accessed'] is not False:raise ValueError('unverified forecast stream')
 native=cutoff(fold,seed);lo=time_ms(2022+fold);end=time_ms(2023+fold);reader=Grid();decimal=DecimalMidpoint()
 with np.load(source,allow_pickle=False) as z:
  t=z['timestamp'];b=z['B'];P=z['P_B0'];n=len(t)
  if t.dtype!=np.int64 or np.any(np.diff(t)<=0) or np.any((t<lo)|(t>=end)) or b.shape!=(n,) or P.shape!=(n,4):raise ValueError('forecast clock or shape')
  group=np.sum(P>.5,axis=1).astype(np.int8);clock_hash=hashlib.sha256(np.ascontiguousarray(t).tobytes()).hexdigest();b_hash=hashlib.sha256(np.ascontiguousarray(b).tobytes()).hexdigest()
  price_hashes={k:v['sha256'] for k,v in reader.months.items() if f'{2022+fold}-01'<=k<=f'{2022+fold}-12'}
  if len(price_hashes)!=12:raise ValueError('incomplete price month inventory')
  specs={};pending=[]
  for key in KEYS:
   cond,arm,screen=key;threshold=native if screen=='native' else .2
   spec={'design_sha256':dh,'forecast_sha256':mark['E_sha256'],'clock_sha256':clock_hash,'breakout_sha256':b_hash,'grid_month_hashes':price_hashes,'grid_source_identity':list(reader._identity()),'fold':fold,'seed':seed,'policy':'|'.join(key),'cutoff':threshold,'lo':lo,'end':end};specs[key]=spec
   path=_safe(fold,seed,key)
   if (path/'COMMIT.json').exists():verify(path,spec)
   else:pending.append(key)
  grid=reader.read(lo,end) if pending else None;started=time.monotonic()
  for i,key in enumerate(pending):
   cond,arm,screen=key;field=f'p_{cond}_{arm}';p=z[field]
   if p.shape!=(n,) or not np.isfinite(p).all():raise ValueError('invalid directional forecast')
   ref=prior_control(fold,seed,arm,screen) if cond=='X0' else None
   atomic('phase4a_status.json',{'phase':'production_replay','fold':fold,'seed':seed,'policy':'|'.join(key),'cell_completed':22-len(pending)+i,'cell_total':22})
   result=account(t,b,p,np.ones(n,dtype=bool),native,screen,lo,end,grid,decimal.direction,arm,group=group if ref else None,control=ref)
   commit(fold,seed,key,specs[key],result)
   print(json.dumps({'phase':'replay_verified','fold':fold,'seed':seed,'policy':'|'.join(key),'cell_completed':22-len(pending)+i+1,'cell_total':22,'elapsed_s':round(time.monotonic()-started,2)}),flush=True)
  return commit_cell(fold,seed,specs,dh)
