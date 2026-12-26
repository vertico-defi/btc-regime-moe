"""Independent saved-account, linked-path and paired-bootstrap reconciliation."""
import hashlib,json,math,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path[:0]=[str(HERE),str(ROOT/'phase5a_runner/src')]
import numpy as np,numerics as n
from worker5a import Context
from keys5a import KEYS
ctx=Context();P4A=ROOT.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';P4B=ROOT.parent/'gate_hierarchical_moe_phase4b_20261225T084552Z'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def same(x,y,label,tol=2e-10):
 if not np.allclose(x,y,rtol=0,atol=tol,equal_nan=False):raise ValueError(label+' mismatch')
subprocess.run([sys.executable,'-I','-B',str(HERE/'test_numerics.py')],check=True,timeout=60)
diag=read(HERE/'DIAGNOSIS.json');sc=read(ROOT/'SCIENCE_COMPLETE.json');lockpath=ROOT/'receipts/annual/ALL_VERIFIED.json';lock=read(lockpath)
if diag['status']!='pass_diagnosis_only' or sha(lockpath)!=sc['annual_lock_sha256'] or lock['status']!='verified' or len(lock['records'])!=108:raise ValueError('annual lock provenance')
canonical=ROOT/'review/numeric/canonical.npz'
if sha(canonical)!=diag['source_hashes']['review/numeric/canonical.npz']:raise ValueError('canonical changed')
with np.load(canonical,allow_pickle=False) as z:daily=z['daily'];ext=z['extrema'];dates=z['dates']
parent=P4B/'review/numeric/canonical.npz'
if sha(parent)!='4a8781a074ce3d3c2fe471809648f2aeaf8f7395cfe7bde8df50b924339fb782':raise ValueError('4B cube identity')
with np.load(parent,allow_pickle=False) as z:
 if not np.array_equal(dates,z['dates']) or not np.array_equal(daily[:,:,:,0,:],z['daily'][:,:,:,0,:]) or not np.array_equal(ext[:,:,:,0,:,:],z['extrema'][:,:,:,0,:,:]):raise ValueError('54 inherited X1 control cube mismatch')
records={r['key']:r for r in lock['records']};expected={k.name for k in KEYS}
if set(records)!=expected or len(expected)!=108:raise ValueError('key inventory')
parts=(slice(0,365),slice(365,731),slice(731,1096));corrected=[];max_error=0.;inherited=0
old={(x['year'],x['condition'],x['arm']):x for x in read(ROOT/'review/tables/annual_metrics.json')}
for k in KEYS:
 if not ctx.guard():raise RuntimeError('lost guard')
 row=records[k.name];i=n.SEEDS.index(k.e);j=n.SEEDS.index(k.g);ci=n.CONDITIONS.index(k.condition);ai=n.ARMS.index(k.arm);y=k.fold-1
 p=(P4A/'cells'/f'fold{k.fold}_seed{k.e}'/'accounts'/f'X1_{k.arm}_p20'/'account.npz') if row['origin']=='4a' else ((P4B/'accounts'/k.name/'account.npz') if row['origin']=='4b' else (ROOT/'accounts'/k.name/'account.npz'))
 if sha(p)!=row['account_sha256']:raise ValueError('account hash '+k.name)
 with np.load(p,allow_pickle=False) as z:actual=z['daily'];ex=z['extrema']
 if not np.array_equal(actual,daily[parts[y],i,j,ci,ai]) or not np.array_equal(ex,ext[y,i,j,ci,ai]):raise ValueError('keyed account/panel mismatch '+k.name)
 computed=math.prod(1+float(v) for v in actual)-1;error=abs(computed-float(ex[2]-1));max_error=max(error,max_error)
 if error>2e-10:raise ValueError('private account terminal mismatch '+k.name)
 inherited+=row['origin'] in ('4a','4b')
if inherited!=54:raise ValueError('inherited inventory')
for yi,year in enumerate(n.YEARS):
 d=daily[parts[yi]]
 for ci,c in enumerate(n.CONDITIONS):
  for ai,a in enumerate(n.ARMS):
   x,mean=n.annual(d,ci,ai);ref=n.annual_reference(d,ci,ai);same(x,ref,'independent annual');same(ref+1,ext[yi,:,:,ci,ai,2],'terminal wealth');prior=old[(year,c,a)];sr=n.sharpe(d)[:,:,ci,ai]
   same([float(sr.mean()),float(ext[yi,:,:,ci,ai,3].mean()),float(ext[yi,:,:,ci,ai,4].mean())],[prior['sharpe'],prior['max_drawdown'],prior['turnover']],'annual non-return')
   corrected.append({**prior,'gross_return':mean,'published_gross_return':prior['gross_return'],'delta_percentage_points':100*(mean-prior['gross_return'])})
paths={(x['e'],x['g'],x['condition'],x['arm']):x for x in read(ROOT/'review/tables/linked_paths.json')}
if len(paths)!=36:raise ValueError('linked key inventory')
for i,e in enumerate(n.SEEDS):
 for j,g in enumerate(n.SEEDS):
  for ci,c in enumerate(n.CONDITIONS):
   for ai,a in enumerate(n.ARMS):
    arr=daily[:,i,j,ci,ai];gross=math.prod(1+float(v) for v in arr)-1;sh=float(n.sharpe(arr));peak=1.;capital=1.;draw=0.;turn=0.
    for y in range(3):
     lo,hi,end,inner,tr=map(float,ext[y,i,j,ci,ai]);draw=max(draw,inner,1-capital*lo/peak);peak=max(peak,capital*hi);capital*=end;turn+=tr
    x=paths[(e,g,c,a)];same([gross,sh,draw,turn],[x['gross_return'],x['sharpe'],x['max_drawdown'],x['turnover']],'linked path')
print('Accounts and linked paths verified; starting 5,000-draw paired bootstrap',flush=True)
computed=n.bootstrap(daily,ctx.guard);saved={(r['contrast'],r['block_days']):r for r in read(ROOT/'review/tables/intervals.json')}
if len(computed)!=30 or len(saved)!=30:raise ValueError('bootstrap inventory')
max_boot=0.
for row in computed:
 other=saved[(row['contrast'],row['block_days'])]
 for k in ('estimate','lower','upper'):
  error=abs(row[k]-other[k]);max_boot=max(max_boot,error)
  if error>1e-10:raise ValueError('bootstrap mismatch '+str((row['contrast'],row['block_days'],k,error)))
 for k in ('valid','undefined','conditional_on_finite'):
  if row[k]!=other[k]:raise ValueError('bootstrap count mismatch')
result={'status':'pass_independent_numerical_reconciliation','annual_accounts':108,'inherited_accounts':54,'daily_returns':39456,'linked_paths':36,'annual_rows':12,'contrasts':10,'bootstrap_intervals':30,'bootstrap_draws_per_block':5000,'max_account_terminal_error':max_error,'max_bootstrap_abs_error':max_boot,'original_design_sha256':sc['design_sha256'],'canonical_sha256':sha(canonical),'parent_canonical_sha256':sha(parent),'annual_lock_sha256':sha(lockpath),'corrected_annual':corrected}
p=HERE/'NUMERICAL_VERIFIED.json'
with p.open('x') as out:json.dump(result,out,sort_keys=True,indent=2);out.write('\n')
print(json.dumps({k:v for k,v in result.items() if k!='corrected_annual'},sort_keys=True),flush=True)
