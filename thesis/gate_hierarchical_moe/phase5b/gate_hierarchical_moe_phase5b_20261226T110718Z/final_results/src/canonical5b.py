"""Build the private dated panel from independently locked annual accounts."""
import io,json
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import annual_lock5b,evaluation5b,fit_stage5b,models5b,store5b
from registry5b import KEYS,FOLDS,SEEDS

def _read(p):
 p=Path(p).absolute()
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing canonical dependency')
 return json.loads(p.read_text())
def _account(root,key):
 if key.inherited:
  import receipt5b
  if receipt5b._scope(root)=='synthetic':
   folder=root/'synthetic_parent/accounts'/key.name;binding=_read(folder/'binding.json');out=store5b.verify_arrays(folder,'fixture_inherited',key.name,binding)
   if out is None or binding.get('scope')!='synthetic-only':raise ValueError('missing synthetic inherited account')
   return {x:out[x] for x in ('daily','extrema','trades')}
  folder=root.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z'/'cells'/f'fold{key.fold}_seed{key.seed}'/'accounts'/('X1_F_p20' if key.policy=='OP' else 'X3_F_p20')
  with np.load(folder/'account.npz',allow_pickle=False) as z:return {x:z[x].copy() for x in ('daily','extrema','trades')}
 folder=root/'accounts'/key.name;binding=_read(folder/'binding.json');out=store5b.verify_arrays(folder,'annual_account',key.name,binding)
 if out is None:raise ValueError('missing annual account')
 return {x:out[x] for x in ('daily','extrema','trades')}
def _active_days(trades,lo,days):
 active=np.zeros(days,dtype=bool)
 for row in trades:
  start=int(row['entry']);end=int(row['exit'])
  if not lo<=start<end<=lo+days*86400000:raise ValueError('trade outside annual calendar')
  a=(start-lo)//86400000;b=(end-1-lo)//86400000;active[a:b+1]=True
 return int(active.sum())
def build(root,design,guard,fits):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('lost resource guard')
 lock=annual_lock5b.verify(root,design,guard);daily=np.empty((1096,3,14),dtype=np.float64);extrema=np.empty((3,3,14,5),dtype=np.float64);trades_count=np.zeros((3,3,14),dtype=np.int64);active_days=np.zeros_like(trades_count);zeros=np.zeros_like(trades_count);records={x['key']:x for x in _read(root/annual_lock5b.REL)['records']};manual=np.empty((3,3,14),dtype=np.float64)
 for key in KEYS:
  if guard() is not True:raise RuntimeError('lost resource guard')
  y,e,p=key.coord;out=_account(root,key);d=out['daily'];ext=out['extrema'];tr=out['trades'];days=evaluation5b.DAYS[y];lo=int(datetime(key.year,1,1,tzinfo=timezone.utc).timestamp()*1000)
  if d.shape!=(days,) or ext.shape!=(5,) or d.dtype!=np.float64 or ext.dtype!=np.float64 or 'ret' not in (tr.dtype.names or ()) or np.any(~np.isfinite(tr['ret'])) or np.any(tr['ret']<=-1):raise ValueError('invalid canonical account '+key.name)
  wealth=float(np.prod(1+d));ledger=float(np.prod(1+tr['ret']))
  if abs(wealth-float(ext[2]))>2e-10 or abs(ledger-float(ext[2]))>2e-10 or records[key.name]['days']!=days:raise ValueError('individual annual and ledger reconciliation '+key.name)
  daily[evaluation5b.PARTS[y],e,p]=d;extrema[y,e,p]=ext;manual[y,e,p]=wealth-1;trades_count[y,e,p]=len(tr);active_days[y,e,p]=_active_days(tr,lo,days);zeros[y,e,p]=np.count_nonzero(d==0)
 for y,band in enumerate(evaluation5b.PARTS):
  for p in range(14):
   independent=np.prod(1+daily[band,:,p],axis=0)-1
   if independent.shape!=(3,) or not np.allclose(independent,manual[y,:,p],rtol=0,atol=2e-10):raise ValueError('annual seed/policy axis reconciliation')
 selected=[];selection_hashes=[]
 for fold in FOLDS:
  marker=root/'models'/f'fold{fold}'/'S'/'COMMIT.json'
  if not marker.is_file() or marker.is_symlink():raise ValueError('missing sealed selection')
  sel=fits.single(fold)['single_expert']-1;selected.append(sel);selection_hashes.append(fit_stage5b.bytes_sha(marker))
 selected=np.asarray(selected,dtype=np.int8);dates=np.arange('2023-01-01','2026-01-01',dtype='datetime64[D]');evaluation5b.validate(dates,daily,extrema,selected)
 loss_sum=np.empty((1096,3));loss_count=np.empty((1096,3),dtype=np.int64)
 for fold in FOLDS:
  for seed in SEEDS:
   folder=root/'numeric/ll01'/f'fold{fold}_e{seed}';binding=_read(folder/'binding.json');v=store5b.verify_arrays(folder,'LL01_daily',f'fold{fold}_e{seed}_K6_p20',binding)
   if v is None or binding.get('annual_lock_sha256')!=lock['sha256'] or binding.get('design_sha256')!=design:raise ValueError('unverified LL01 evidence')
   y=fold-1;e=SEEDS.index(seed);band=evaluation5b.PARTS[y]
   if v['loss_difference_sum'].shape!=(evaluation5b.DAYS[y],) or v['count'].shape!=(evaluation5b.DAYS[y],):raise ValueError('LL01 date support')
   loss_sum[band,e]=v['loss_difference_sum'];loss_count[band,e]=v['count']
 arrays={'dates':dates,'daily':daily,'extrema':extrema,'selected':selected,'seeds':np.asarray(SEEDS,dtype=np.int64),'policies':np.asarray(models5b.POLICIES),'loss_sum':loss_sum,'loss_count':loss_count,'trade_count':trades_count,'active_days':active_days,'zero_days':zeros}
 out=io.BytesIO();np.savez_compressed(out,**arrays);payload=out.getvalue();path=root/'numeric/canonical.npz';commit=root/'numeric/CANONICAL_COMMIT.json';binding={'schema':'phase5b-canonical-v1','design_sha256':design,'annual_lock_sha256':lock['sha256'],'selection_commit_sha256':selection_hashes,'canonical_sha256':store5b.sha(payload),'annual_accounts':126,'daily_records':46032}
 store5b.put_once(path,payload);store5b.put_once(commit,store5b.encode(binding))
 if fit_stage5b.bytes_sha(path)!=binding['canonical_sha256'] or _read(commit)!=binding:raise ValueError('canonical commitment changed')
 with np.load(path,allow_pickle=False) as z:loaded={k:z[k] for k in z.files}
 if set(loaded)!=set(arrays) or any(not np.array_equal(loaded[k],arrays[k]) for k in arrays):raise ValueError('canonical round-trip mismatch')
 return binding
