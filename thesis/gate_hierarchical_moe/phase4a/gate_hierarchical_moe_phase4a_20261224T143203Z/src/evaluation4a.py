"""Intermediate Phase 4A evaluation of fully committed canonical accounts.

This component does not write scientific completion receipts.
"""
import hashlib,json,os
from pathlib import Path
import numpy as np
from inputs4a import ROOT
from feature_stage4a import sha,atomic
from metrics4a import economics
from inference4a import infer,KEYS
from registry4a import CONDITIONS,ARMS,SCREENS,canonical
from store4a import verify as verify_account
from sensitivity4a import summarize as sensitivity

LENGTHS=(365,366,365)

def verify_cell_inputs(fold,seed,design_hash):
 from grid4a import Grid
 from replay_stage4a import cutoff,time_ms
 root=ROOT/f'forecasts/fold{fold}_seed{seed}';marker=json.loads((root/'COMMIT.json').read_text());source=root/'E.npz'
 if marker.get('status')!='pass' or marker['spec']['design_sha256']!=design_hash or marker.get('E_labels_accessed') is not False or sha(source)!=marker['E_sha256']:raise ValueError('forecast source identity')
 with np.load(source,allow_pickle=False) as z:t=z['timestamp'];b=z['B']
 lo=time_ms(2022+fold);end=time_ms(2023+fold)
 if t.dtype!=np.int64 or np.any(np.diff(t)<=0) or np.any((t<lo)|(t>=end)) or b.shape!=t.shape or not np.isfinite(b).all():raise ValueError('forecast source clock')
 grid=Grid();months={k:v['sha256'] for k,v in grid.months.items() if f'{2022+fold}-01'<=k<=f'{2022+fold}-12'}
 if len(months)!=12:raise ValueError('grid inventory')
 return {'forecast_sha256':marker['E_sha256'],'clock_sha256':hashlib.sha256(np.ascontiguousarray(t).tobytes()).hexdigest(),'breakout_sha256':hashlib.sha256(np.ascontiguousarray(b).tobytes()).hexdigest(),'grid_month_hashes':months,'grid_source_identity':list(grid._identity()),'native':cutoff(fold,seed),'lo':lo,'end':end}

def _cell(fold,seed,design_hash):
 p=ROOT/f'cells/fold{fold}_seed{seed}';marker=p/'COMMIT.json';data=p/'economics.npz'
 if not marker.is_file() or not data.is_file():raise ValueError('missing account cell')
 m=json.loads(marker.read_text())
 if m.get('status')!='pass' or m.get('pilot') is not False or m.get('design_sha256')!=design_hash or sha(data)!=m.get('economics_sha256') or (m.get('fold'),m.get('seed'))!=(fold,seed):raise ValueError('unverified account cell')
 if set(m.get('accounts',{}))!={'|'.join(k) for k in KEYS}:raise ValueError('incomplete canonical account receipts')
 inputs=verify_cell_inputs(fold,seed,design_hash);verified=[]
 for key in KEYS:
  account=p/'accounts'/'_'.join(key);receipt=account/'COMMIT.json'
  if not receipt.is_file() or sha(receipt)!=m['accounts']['|'.join(key)]:raise ValueError('account receipt mismatch')
  item=json.loads(receipt.read_text())
  if item.get('status')!='pass' or item.get('pilot') is not False or sha(account/'account.npz')!=item.get('sha256'):raise ValueError('account data mismatch')
  spec=item['spec']
  if (spec.get('fold'),spec.get('seed'),spec.get('policy'),spec.get('design_sha256'))!=(fold,seed,'|'.join(key),design_hash):raise ValueError('account input binding mismatch')
  for field in ('forecast_sha256','clock_sha256','breakout_sha256','grid_month_hashes','grid_source_identity','lo','end'):
   if spec.get(field)!=inputs[field]:raise ValueError('account dependency mismatch '+field)
  if spec['cutoff']!=(inputs['native'] if key[2]=='native' else .2):raise ValueError('account cutoff mismatch')
  verified.append(verify_account(account,spec))
 with np.load(data,allow_pickle=False) as z:
  r=z['returns'];ext=z['extrema'];valid=z['valid'];keys=z['keys']
 if r.shape!=(22,LENGTHS[fold-1]) or ext.shape!=(22,5) or valid.shape!=r.shape or valid.dtype!=bool or not valid.all():raise ValueError('invalid canonical annual geometry')
 if keys.tolist()!=['|'.join(k) for k in KEYS]:raise ValueError('canonical policy key mismatch')
 if not np.array_equal(r,np.stack([a['daily'] for a in verified])) or not np.array_equal(ext,np.stack([a['extrema'] for a in verified])):raise ValueError('cell economics differ from account commits')
 economics([r],[ext]);return r,ext

def val(v):
 v=float(v);return v if np.isfinite(v) else None

def run():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('evaluation requires guard')
 design=ROOT/'DESIGN_FROZEN.json';cfg=ROOT/'CONFIG_FROZEN.json';pilot=ROOT/'pilot/INTEGRATED_VERIFIED.json'
 if not all(p.is_file() for p in (design,cfg,pilot)):raise RuntimeError('evaluation prerequisites absent')
 d=json.loads(design.read_text());c=json.loads(cfg.read_text());p=json.loads(pilot.read_text());dh=sha(design)
 if d.get('status')!='frozen_complete' or c.get('design_sha256')!=dh or c.get('pilot_sha256')!=sha(pilot) or p.get('status')!='pass':raise ValueError('unverified design or integrated pilot')
 cells={(f,s):_cell(f,s,dh) for f in (1,2,3) for s in (42,43,44)}
 logical=[(c,a,s) for c in CONDITIONS for a in ARMS for s in SCREENS];canonical_index={k:i for i,k in enumerate(KEYS)};annual=[];linked=[];slice_2425=[]
 for seed in (42,43,44):
  for fold in (1,2,3):
   r,e=cells[(fold,seed)];metrics=economics([r],[e])
   for key in logical:
    i=canonical_index[canonical(*key)];annual.append({'year':2022+fold,'seed':seed,'condition':key[0],'arm':key[1],'screen':key[2],**{k:val(metrics[k][i]) for k in ('gross_return','sharpe','max_drawdown','turnover')}})
  r=[cells[(f,seed)][0] for f in (1,2,3)];e=[cells[(f,seed)][1] for f in (1,2,3)];metrics=economics(r,e);slice_metrics=economics(r[1:],e[1:])
  for key in logical:
   i=canonical_index[canonical(*key)];linked.append({'seed':seed,'condition':key[0],'arm':key[1],'screen':key[2],**{k:val(metrics[k][i]) for k in ('gross_return','sharpe','max_drawdown','turnover')}})
   slice_2425.append({'seed':seed,'condition':key[0],'arm':key[1],'screen':key[2],**{k:val(slice_metrics[k][i]) for k in ('gross_return','sharpe','max_drawdown','turnover')}})
 daily=np.concatenate([np.stack([cells[(f,s)][0].T for s in (42,43,44)],axis=1) for f in (1,2,3)],axis=0)
 if daily.shape!=(1096,3,22) or len(annual)!=216 or len(linked)!=72 or len(slice_2425)!=72:raise ValueError('incomplete evaluation matrix')
 intervals=infer(daily)
 if len(intervals)!=132 or len({(x['screen'],x['contrast']) for x in intervals})!=44:raise ValueError('incomplete statistical registry')
 sens=sensitivity(daily)
 if len(sens)!=44:raise ValueError('incomplete sensitivity registry')
 atomic('review/tables/annual.json',annual);atomic('review/tables/linked.json',linked);atomic('review/tables/intervals.json',intervals);atomic('review/tables/sensitivity.json',sens);atomic('review/tables/slice_2024_2025.json',slice_2425)
 result={'status':'pass_intermediate','annual_logical':len(annual),'annual_canonical':198,'linked_logical':len(linked),'slice_2024_2025_logical':len(slice_2425),'linked_canonical':66,'daily_canonical':daily.size,'contrasts':44,'intervals':132,'design_sha256':dh,'config_sha256':sha(cfg),'pilot_sha256':sha(pilot),'tables':{name:sha(ROOT/'review/tables'/name) for name in ('annual.json','linked.json','intervals.json','sensitivity.json','slice_2024_2025.json')},'limitations':'Additional diagnostics, report, archive and publication remain required.'}
 atomic('evaluation_intermediate.json',result);print(json.dumps(result),flush=True);return result
