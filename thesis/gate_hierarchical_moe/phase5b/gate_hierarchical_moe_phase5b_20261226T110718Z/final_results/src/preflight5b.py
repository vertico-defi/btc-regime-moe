"""Guarded authentication of the accepted Phase 5A parent and numerical control."""
import hashlib,importlib.util,io,json,os,stat,sys,zipfile
from datetime import datetime,timezone
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];EX=ROOT.parent
sys.path.insert(0,str(HERE));from context5b import Context
ctx=Context();P5=EX/'gate_hierarchical_moe_phase5a_20261225T152253Z';P4A=EX/'gate_hierarchical_moe_phase4a_20261224T143203Z';P4B=EX/'gate_hierarchical_moe_phase4b_20261225T084552Z'
def sha(p):
 if p.is_symlink() or not p.is_file() or p.resolve()!=p:raise ValueError('unsafe/missing input '+str(p))
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def read(p):return json.loads(p.read_text())
refs={ROOT/'PROTOCOL.md':'b1cf527887212445f84206786bc7934672326e11f58472830359206c36c322d4',P5/'DESIGN_FROZEN.json':'54c2b5da917c6bd0b1be1d1ae61b229ebadfe2c595d1b8b99248bf7ffc402cd9',P5/'CODE_MANIFEST.json':'0ceaa5b93788c13fcd874b9e94b9d04e5da9317be87a81020c38eedf51642e9f',P5/'SCIENCE_COMPLETE.json':'7fc0213ebff3e5b5d4bb8cff36223ff8c6db486b97930e902433ea1e07164ba0',P5/'review/numeric/canonical.npz':'766b4501c80f55a7fcaf4db4af9de496614ce5e9b1399c16320787498e2c7944',P5/'receipts/annual/ALL_VERIFIED.json':'60b81b024fa3ce011a31df2e4db458b246610bd7e35f4e1f6c7e7ba89002177e',P4B/'CODE_MANIFEST.json':'db493291dd23caa784bcf070025fd2c9999c3c34a350719d78efd521abcec5b5',P4A/'DESIGN_FROZEN.json':'4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37',P4A/'SCIENCE_COMPLETE.json':'22d7f120d46affa5bc3974d34709fa374d1f5cf8e4cfc15ab6364fa6c23fbda0',EX/'gate_hierarchical_moe/split_manifest.json':'cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f'}
for p,h in refs.items():
 if not ctx.guard() or sha(p)!=h:raise ValueError('pinned source mismatch '+str(p))
manifest=read(P5/'CODE_MANIFEST.json');science=read(P5/'SCIENCE_COMPLETE.json')
if len(manifest)!=88 or len(science['files'])!=402:raise ValueError('parent source inventory')
for n,h in manifest.items():
 if not ctx.guard() or sha(P5/'phase5a_runner'/n)!=h:raise ValueError('parent source changed '+n)
for n,h in science['files'].items():
 if not ctx.guard() or sha(P5/n)!=h:raise ValueError('parent science changed '+n)
c=P5/'correction_v1';accept=read(c/'AMENDED_ACCEPTANCE.json');corr=read(c/'CORRECTION_ACCEPTED.json');insp=read(c/'INSPECTION_ACCEPTED.json')
if accept['status']!='PHASE5A_AMENDED_ACCEPTED' or accept['correction_commit']!='2d4c37bb8cd73363f8eaf8f702138a50538aadcc' or accept['acceptance_commit']!='113a6e0edb79469e5df4c269c2d5c1c75da24963' or accept['correction_acceptance_sha256']!=sha(c/'CORRECTION_ACCEPTED.json') or accept['inspection_acceptance_sha256']!=sha(c/'INSPECTION_ACCEPTED.json') or corr['status']!='pass_correction_acceptance' or insp['status']!='pass_inspection_amendment_acceptance' or insp['supported_command']!='bash inspection/inspect.sh':raise ValueError('5A amendment acceptance')
zp=c/'phase5a_annual_correction_review_small.zip'
if zp.stat().st_size!=1801755 or sha(zp)!='144ded3011ab92ed9e6647396ba7f3e15fee5cf26a965a126b6c411e3125ec89':raise ValueError('corrected ZIP identity')
with zipfile.ZipFile(zp) as z:
 infos=z.infolist();names=[x.filename for x in infos]
 if len(names)!=260 or len(set(names))!=len(names) or z.testzip() is not None or sum(x.file_size for x in infos)>128*1024*1024:raise ValueError('ZIP inventory/CRC')
 for x in infos:
  p=PurePosixPath(x.filename)
  if p.is_absolute() or '..' in p.parts or '\\' in x.filename or stat.S_ISLNK(x.external_attr>>16) or x.file_size>32*1024*1024:raise ValueError('unsafe ZIP member')
 manifestz=json.loads(z.read('MANIFEST.json'))
 if [x['path'] for x in manifestz]!=sorted(x['path'] for x in manifestz) or {x['path'] for x in manifestz}!=set(names)-{'MANIFEST.json'}:raise ValueError('ZIP manifest')
 for item in manifestz:
  b=z.read(item['path'])
  if len(b)!=item['bytes'] or hashlib.sha256(b).hexdigest()!=item['sha256']:raise ValueError('ZIP member mismatch '+item['path'])
 if hashlib.sha256(z.read('numeric/canonical.npz')).hexdigest()!=refs[P5/'review/numeric/canonical.npz']:raise ValueError('ZIP numerical panel')
# Import only the separately sealed numerical correction after its hash is checked.
seal=read(c/'SOURCE_FROZEN_v2.json');source=c/'numerics.py'
if sha(source)!=seal['files']['numerics.py'] or sha(c/'SOURCE_FROZEN_v2.json')!=accept['correction_source_freeze_sha256']:raise ValueError('correction source identity')
spec=importlib.util.spec_from_file_location('authenticated_parent_numerics',source);num=importlib.util.module_from_spec(spec);spec.loader.exec_module(num)
import numpy as np
with np.load(P5/'review/numeric/canonical.npz',allow_pickle=False) as z:daily=z['daily'];ext=z['extrema'];dates=z['dates']
if daily.shape!=(1096,3,3,2,2) or ext.shape!=(3,3,3,2,2,5) or not np.array_equal(dates.astype(str),np.arange('2023-01-01','2026-01-01',dtype='datetime64[D]').astype(str)):raise ValueError('parent control axes')
corrected={(x['year'],x['condition'],x['arm']):x for x in read(c/'annual_corrected.json')['rows']};old={(x['year'],x['condition'],x['arm']):x for x in read(P5/'review/tables/annual_metrics.json')};parts=(slice(0,365),slice(365,731),slice(731,1096));terminal_error=0.
for yi,y in enumerate((2023,2024,2025)):
 d=daily[parts[yi]]
 for ci,cond in enumerate(('X1','X1H')):
  for ai,arm in enumerate(('A','N')):
   x,mean=num.annual(d,ci,ai);ref=num.annual_reference(d,ci,ai);bad=float((np.prod(1+d[:,:,ci,ai],axis=0)-1).mean());row=corrected[(y,cond,arm)]
   if x.shape!=(3,3) or not np.allclose(x,ref,rtol=0,atol=2e-10) or abs(mean-row['gross_return'])>2e-10 or abs(bad-old[(y,cond,arm)]['gross_return'])>1e-14:raise ValueError('parent annual control mismatch')
   terminal_error=max(terminal_error,float(np.max(np.abs(1+x-ext[yi,:,:,ci,ai,2]))))
if terminal_error>2e-10:raise ValueError('parent terminal mismatch')
paths={(x['e'],x['g'],x['condition'],x['arm']):x for x in read(P5/'review/tables/linked_paths.json')}
if len(paths)!=36:raise ValueError('parent linked inventory')
import math
for i,e in enumerate((42,43,44)):
 for j,g in enumerate((42,43,44)):
  for ci,cond in enumerate(('X1','X1H')):
   for ai,arm in enumerate(('A','N')):
    x=daily[:,i,j,ci,ai];capital=peak=1.;dd=turn=0.
    for yi in range(3):
     lo,hi,end,inner,tr=map(float,ext[yi,i,j,ci,ai]);dd=max(dd,inner,1-capital*lo/peak);peak=max(peak,capital*hi);capital*=end;turn+=tr
    got=paths[(e,g,cond,arm)];actual=[math.prod(1+float(v) for v in x)-1,float(num.sharpe(x)),dd,turn]
    if not np.allclose(actual,[got['gross_return'],got['sharpe'],got['max_drawdown'],got['turnover']],atol=2e-10,rtol=0):raise ValueError('parent linked metric')
print('Parent annual and linked controls passed; recomputing paired intervals',flush=True)
intervals=num.bootstrap(daily,ctx.guard);saved={(r['contrast'],r['block_days']):r for r in read(P5/'review/tables/intervals.json')}
if len(intervals)!=30 or len(saved)!=30:raise ValueError('parent interval count')
for row in intervals:
 original=saved[(row['contrast'],row['block_days'])]
 if any(row[k]!=original[k] for k in ('valid','undefined','conditional_on_finite')) or not np.allclose([row[k] for k in ('estimate','lower','upper')],[original[k] for k in ('estimate','lower','upper')],rtol=0,atol=1e-10):raise ValueError('parent interval mismatch')
import shutil
accounts=list((P5/'accounts').glob('*/account.npz'));forecasts=list((P5/'forecasts').glob('*/forecast.npz'))
if len(accounts)!=54 or len(forecasts)!=54:raise ValueError('parent storage samples missing')
free=shutil.disk_usage(ROOT).free;reserve=read(ROOT/'space_budget.json')['reserve_bytes'];account_sizes=[p.stat().st_size for p in accounts];forecast_sizes=[p.stat().st_size for p in forecasts]
result={'status':'pass_parent_provenance_and_control_only','utc':datetime.now(timezone.utc).isoformat(),'parent_design_sha256':refs[P5/'DESIGN_FROZEN.json'],'parent_archive_sha256':sha(zp),'parent_source_files':len(manifest),'parent_science_dependencies':len(science['files']),'parent_annual_accounts':108,'parent_linked_paths':36,'parent_bootstrap_intervals':30,'bootstrap_draws_per_block':5000,'terminal_max_abs_error':terminal_error,'available_bytes':free,'initial_protected_reserve_bytes':reserve,'additional_guard_headroom_bytes':6*1024**3,'parent_account_max_bytes':max(account_sizes),'parent_forecast_max_bytes':max(forecast_sizes),'production_storage_budget':'pending pilot measurement and projected growth','training_started':False,'publication_remote_verification':'pending independently; does not block science'}
p=ROOT/'receipts/parent_preflight.json'
with p.open('x') as out:json.dump(result,out,sort_keys=True,indent=2);out.write('\n');out.flush();os.fsync(out.fileno())
print(json.dumps(result,sort_keys=True),flush=True)
