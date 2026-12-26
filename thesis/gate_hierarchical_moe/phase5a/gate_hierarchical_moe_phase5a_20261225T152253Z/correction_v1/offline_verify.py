"""Independent correction verifier for clean network-isolated review extraction."""
import hashlib,json,math,os,re,subprocess,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent;CORR=ROOT/'correction_v1'
if os.readlink('/proc/self/ns/net')==os.environ.get('PHASE5A_PARENT_NETNS'):raise RuntimeError('network not isolated')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def close(x,y,label,tol=2e-10):
 if not np.allclose(x,y,rtol=0,atol=tol,equal_nan=False):raise ValueError(label)
def annual(d,ci,ai):
 out=np.empty((3,3))
 for i in range(3):
  for j in range(3):out[i,j]=math.prod(1+float(v) for v in d[:,i,j,ci,ai])-1
 return out
def validate_mean(d,ci,ai,reported):
 v=annual(d,ci,ai)
 if abs(math.fsum(map(float,v.flat))/9-reported)>2e-10:raise ValueError('annual mean mismatch')
 return v
# A fixture with distinct seed, condition and arm values must reject the old reduction.
t,i,j,c,a=np.indices((7,3,3,2,2));fixture=(1+t+7*i+19*j+53*c+101*a)*1e-5;good=annual(fixture,1,1);validate_mean(fixture,1,1,float(good.mean()));bad=float((np.prod(1+fixture[:,:,1,1],axis=0)-1).mean())
try:validate_mean(fixture,1,1,bad)
except ValueError:pass
else:raise AssertionError('old annual bug was accepted')
seal=read(CORR/'SOURCE_FROZEN_v2.json')
if seal['status']!='frozen_correction_source':raise ValueError('source freeze')
for name,want in seal['files'].items():
 p=CORR/name
 if p.is_symlink() or not p.is_file() or sha(p)!=want:raise ValueError('source changed '+name)
with np.load(ROOT/'numeric/canonical.npz',allow_pickle=False) as z:daily=z['daily'];ext=z['extrema'];dates=z['dates']
if daily.shape!=(1096,3,3,2,2) or ext.shape!=(3,3,3,2,2,5) or not np.array_equal(dates.astype(str),np.arange('2023-01-01','2026-01-01',dtype='datetime64[D]').astype(str)) or not np.isfinite(daily).all() or np.any(daily<=-1) or not np.isfinite(ext).all():raise ValueError('panel identity')
if sha(ROOT/'numeric/canonical.npz')!='766b4501c80f55a7fcaf4db4af9de496614ce5e9b1399c16320787498e2c7944':raise ValueError('panel hash')
rows=read(CORR/'annual_corrected.json')['rows'];old=read(ROOT/'review/tables/annual_metrics.json');by={(x['year'],x['condition'],x['arm']):x for x in rows};prior={(x['year'],x['condition'],x['arm']):x for x in old};parts=(slice(0,365),slice(365,731),slice(731,1096))
if len(by)!=12 or len(prior)!=12:raise ValueError('annual key count')
for y,year in enumerate((2023,2024,2025)):
 d=daily[parts[y]]
 for ci,cname in enumerate(('X1','X1H')):
  for ai,arm in enumerate(('A','N')):
   x=by[(year,cname,arm)];before=prior[(year,cname,arm)];returns=validate_mean(d,ci,ai,x['gross_return']);close(1+returns,ext[y,:,:,ci,ai,2],'108 annual terminal values')
   wrong=float((np.prod(1+d[:,:,ci,ai],axis=0)-1).mean());close(wrong,before['gross_return'],'old negative control',1e-14)
   sh=np.sqrt(365)*d[:,:,:,ci,ai].mean(axis=0)/d[:,:,:,ci,ai].std(axis=0,ddof=1)
   close([sh.mean(),ext[y,:,:,ci,ai,3].mean(),ext[y,:,:,ci,ai,4].mean()],[x['sharpe'],x['max_drawdown'],x['turnover']],'annual other metrics')
paths={(x['e'],x['g'],x['condition'],x['arm']):x for x in read(ROOT/'review/tables/linked_paths.json')}
if len(paths)!=36:raise ValueError('linked key count')
for i,e in enumerate((42,43,44)):
 for j,g in enumerate((42,43,44)):
  for ci,cname in enumerate(('X1','X1H')):
   for ai,arm in enumerate(('A','N')):
    x=daily[:,i,j,ci,ai];r=math.prod(1+float(v) for v in x)-1;sh=np.sqrt(365)*x.mean()/x.std(ddof=1);capital=peak=1.;draw=turn=0.
    for y in range(3):
     lo,hi,end,inner,tr=map(float,ext[y,i,j,ci,ai]);draw=max(draw,inner,1-capital*lo/peak);peak=max(peak,capital*hi);capital*=end;turn+=tr
    got=paths[(e,g,cname,arm)];close([r,sh,draw,turn],[got['gross_return'],got['sharpe'],got['max_drawdown'],got['turnover']],'linked path')
def sharp(x,axis):return np.sqrt(365)*x.mean(axis=axis)/x.std(axis=axis,ddof=1)
def contrasts(s):
 a,n,ah,nh=(s[...,i,j] for i,j in ((0,0),(0,1),(1,0),(1,1)));off=~np.eye(3,dtype=bool);vals={'DH':nh-ah,'D0':n-a,'GN':nh-n,'GA':ah-a,'I':(nh-ah)-(n-a)}
 return {p+'_'+g:(v.mean(axis=(-2,-1)) if g=='all' else v[...,off].mean(axis=-1)) for p,v in vals.items() for g in ('all','off')}
original={(v['contrast'],v['block_days']):v for v in read(ROOT/'review/tables/intervals.json')};point=contrasts(sharp(daily,0));assert len(original)==30
for L in (7,3,14):
 rng=np.random.default_rng(20261219);values={k:[] for k in point}
 for batch in range(50):
  samples=[];offset=0
  for n in (365,366,365):
   starts=rng.integers(0,n-L+1,size=(100,(n+L-1)//L));idx=(starts[:,:,None]+np.arange(L)).reshape(100,-1)[:,:n];samples.append(idx+offset);offset+=n
  result=contrasts(sharp(daily[np.concatenate(samples,axis=1)],1))
  for k,v in result.items():values[k].append(v)
 for name in point:
  draws=np.concatenate(values[name]);finite=draws[np.isfinite(draws)];saved=original[(name,L)]
  if len(finite)!=saved['valid'] or len(draws)-len(finite)!=saved['undefined']:raise ValueError('bootstrap count')
  limits=np.quantile(finite,[.025,.975],method='linear');close([point[name],*limits],[saved['estimate'],saved['lower'],saved['upper']],'bootstrap interval',1e-10)
with tempfile.TemporaryDirectory(prefix='correction-pdf-',dir=os.environ['TMPDIR']) as td:
 for _ in range(2):
  p=subprocess.run(['pdflatex','-no-shell-escape','-halt-on-error','-interaction=nonstopmode','-output-directory',td,'standalone.tex'],cwd=CORR,capture_output=True,text=True,timeout=120)
  if p.returncode:raise RuntimeError('correction LaTeX rebuild failed '+p.stdout[-1000:])
 log=(Path(td)/'standalone.log').read_text(errors='replace')
 if re.search(r'Overfull \\hbox|LaTeX Warning: (?:Reference|Citation).*undefined|There were undefined references',log):raise ValueError('correction LaTeX layout')
 text=subprocess.check_output(['pdftotext','-layout',str(Path(td)/'standalone.pdf'),'-'],text=True,timeout=30)
 for word in ('3.2043','54.2400','-17.8465'):
  if word not in text:raise ValueError('corrected PDF text '+word)
print(json.dumps({'status':'pass_independent_correction_review','network_isolated':True,'latex_rebuilt':True,'annual_accounts':108,'linked_paths':36,'daily_records':39456,'intervals':30,'bootstrap_draws_per_block':5000,'faulty_slice_fixture_rejected':True,'limitations':'No private raw prices, individual ledgers or fitted checkpoints are included.'},sort_keys=True))
