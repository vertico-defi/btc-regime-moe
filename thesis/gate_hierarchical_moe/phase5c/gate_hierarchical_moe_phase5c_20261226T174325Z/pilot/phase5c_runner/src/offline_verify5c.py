"""Independent portable Phase 5C verifier; no project imports or raw data."""
import copy,hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
POLICIES=('E1','K6N','K6');PARTS=(slice(0,365),slice(365,731),slice(731,1096));PAIRS=(('I',2,1),('M',1,0),('T',2,0))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def manifest(root):
 root=Path(root).resolve(strict=True);m=json.loads((root/'MANIFEST.json').read_text())
 if m.get('schema')!='phase5c-review-manifest-v1':raise ValueError('manifest schema')
 if any(p.is_symlink() for p in root.rglob('*')):raise ValueError('symlink in review')
 actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and p!=root/'MANIFEST.json'}
 if actual!=set(m['members']):raise ValueError('manifest inventory')
 for name,v in m['members'].items():
  p=Path(name);q=root/p
  if p.is_absolute() or '\\' in name or any(k in ('.','..') for k in p.parts) or q.is_symlink() or q.resolve()!=q or not q.is_file() or q.stat().st_size!=v['bytes'] or sha(q)!=v['sha256']:raise ValueError('manifest member '+name)
def close(a,b,label,tol=2e-10):
 if a is not None and not np.isfinite(a):a=None
 if b is not None and not np.isfinite(b):b=None
 if (a is None)!=(b is None) or (a is not None and abs(a-b)>tol):raise ValueError('numeric mismatch '+label)
def sharpe(x,axis):
 sd=np.std(x,axis=axis,ddof=1)
 with np.errstate(divide='ignore',invalid='ignore'):r=np.sqrt(365.)*np.mean(x,axis=axis)/sd
 return np.where((sd>0)&(np.ptp(x,axis=axis)>0)&np.isfinite(r),r,np.nan)
def check_weights(spec):
 w=np.asarray(spec['weights'],dtype=np.float64)
 if w.shape!=(3,6) or not np.array_equal(w,np.asarray([[1,0,0,0,0,0],[1,0,0,0,0,0],[.8077384700378316,0,0,0,.19226152996216828,0]],dtype=np.float64)):raise ValueError('weight mismatch')
def check_aliases(d,e,alias):
 rows=alias['records'];expect={f'fold{f}_e{s}_K6N_p20' for f in (1,2) for s in (42,43,44)};actual={x['key'] for x in rows if x['origin']=='authenticated_alias_K6'}
 if actual!=expect or not np.array_equal(d[:731,:,1],d[:731,:,2]) or not np.array_equal(e[:2,:,1],e[:2,:,2]):raise ValueError('alias mismatch')
def metrics(d,e,annual,linked):
 if d.shape!=(1096,3,3) or e.shape!=(3,3,3,5) or not np.isfinite(d).all() or not np.isfinite(e).all() or np.any(d<=-1):raise ValueError('canonical axes')
 am={(x['year'],x['seed'],x['policy']):x for x in annual};lm={(x['seed'],x['policy']):x for x in linked}
 if len(am)!=27 or len(lm)!=9:raise ValueError('metric inventory')
 for y,sl in enumerate(PARTS):
  for j,policy in enumerate(POLICIES):
   vector=np.prod(1+d[sl,:,j],axis=0)-1
   if vector.shape!=(3,):raise ValueError('annual seed axis lost')
   for k,seed in enumerate((42,43,44)):
    row=am[(2023+y,seed,policy)];x=d[sl,k,j];close(vector[k],e[y,k,j,2]-1,'annual terminal')
    for field,v in (('gross_return',vector[k]),('sharpe',sharpe(x,0)),('max_drawdown',e[y,k,j,3]),('turnover',e[y,k,j,4])):close(row[field],v,'annual '+field)
 for k,seed in enumerate((42,43,44)):
  for j,policy in enumerate(POLICIES):
   cap=peak=1.;dd=turn=0.
   for low,high,terminal,within,turnover in e[:,k,j]:dd=max(dd,within,1-cap*low/peak);peak=max(peak,cap*high);cap*=terminal;turn+=turnover
   x=d[:,k,j];gross=np.prod(1+x)-1;close(gross,cap-1,'linked terminal');row=lm[(seed,policy)]
   for field,v in (('gross_return',gross),('sharpe',sharpe(x,0)),('max_drawdown',dd),('turnover',turn)):close(row[field],v,'linked '+field)
def scores(counts,summary,expected):
 if counts.shape!=(1096,3) or np.any(counts<0) or not np.all(counts==np.floor(counts)):raise ValueError('score denominator axes')
 if not np.array_equal(counts[731:].sum(axis=0),expected):raise ValueError('2025 score denominators')
 for c in summary:
  sl=PARTS[c['fold']-1]
  if int(counts[sl,c['seed']-42].sum())!=c['screened_hits']:raise ValueError('score count mismatch')
def match(e,diag):
 cells=diag['cells']
 if len(cells)!=3 or {x['seed'] for x in cells}!={42,43,44}:raise ValueError('diagnostic inventory')
 for c in cells:
  k=c['seed']-42
  for j,p in enumerate(POLICIES):
   q=c['trade_summary'][p]
   if abs(float(e[2,k,j,4])-2*q['fills'])>2e-10:raise ValueError('trade count or turnover mismatch')
  for x in c['pairs'].values():
   if x['left_fills']!=x['common_same_side']+x['simultaneous_opposite']+x['left_only'] or x['right_fills']!=x['common_same_side']+x['simultaneous_opposite']+x['right_only']:raise ValueError('trade matching conservation')
def intervals(d,s,c,rows):
 expected={(r['window'],r['metric'],r['contrast'],r['block_days']):r for r in rows}
 if len(expected)!=36:raise ValueError('interval inventory')
 for length in (7,3,14):
  rng=np.random.default_rng(20261219);draws={(w,m,n):[] for w in ('linked','2025') for m in ('sharpe','log_loss') for n,_,_ in PAIRS}
  for _ in range(50):
   blocks=[];offset=0
   for n in (365,366,365):
    starts=rng.integers(0,n-length+1,size=(100,(n+length-1)//length));blocks.append((starts[...,None]+np.arange(length)).reshape(100,-1)[:,:n]+offset);offset+=n
   ix=np.concatenate(blocks,axis=1)
   for window,k in (('linked',ix),('2025',ix[:,731:])):
    sh=sharpe(d[k],1);den=c[k].sum(1);total=s[k].sum(1)
    with np.errstate(divide='ignore',invalid='ignore'):ll=np.where(den[:,:,None]>0,total/den[:,:,None],np.nan)
    for name,l,r in PAIRS:
     for metric,v in (('sharpe',sh),('log_loss',ll)):
      diff=v[:,:,l]-v[:,:,r];draws[window,metric,name].append(np.where(np.isfinite(diff).all(axis=1),diff.mean(axis=1),np.nan))
  for window,sl in (('linked',slice(None)),('2025',slice(731,None))):
   sh=sharpe(d[None,sl],1);den=c[sl].sum(0);total=s[sl].sum(0)
   with np.errstate(divide='ignore',invalid='ignore'):ll=np.where(den[:,None]>0,total/den[:,None],np.nan)[None,:,:]
   for metric,v in (('sharpe',sh),('log_loss',ll)):
    point={}
    for name,l,r in PAIRS:
     diff=v[0,:,l]-v[0,:,r];point[name]=float(diff.mean()) if np.isfinite(diff).all() else None;sample=np.concatenate(draws[window,metric,name]);valid=sample[np.isfinite(sample)];q=np.quantile(valid,[.025,.975],method='linear') if len(valid) else [None,None];row=expected[window,metric,name,length]
     for field,value in (('estimate',point[name]),('lower',q[0]),('upper',q[1])):close(row[field],value,'interval '+field,1e-10)
     if row['attempted']!=5000 or row['defined']!=len(valid) or row['undefined']!=5000-len(valid):raise ValueError('bootstrap accounting')
    if all(point[x] is not None for x in ('I','M','T')):close(point['T'],point['I']+point['M'],'contrast decomposition',1e-10)
    aa,bb,cc=(np.concatenate(draws[window,metric,n]) for n in ('I','M','T'));ok=np.isfinite(aa)&np.isfinite(bb)&np.isfinite(cc)
    if np.any(np.abs(cc[ok]-aa[ok]-bb[ok])>1e-10):raise ValueError('draw decomposition')
def verify(root):
 root=Path(root).resolve(strict=True);manifest(root)
 with np.load(root/'numeric/canonical.npz',allow_pickle=False) as z:c={k:z[k] for k in z.files}
 with np.load(root/'numeric/scoring.npz',allow_pickle=False) as z:s={k:z[k] for k in z.files}
 if not np.array_equal(c['seeds'],[42,43,44]) or list(c['policies'])!=list(POLICIES) or not np.array_equal(c['dates'],np.arange('2023-01-01','2026-01-01',dtype='datetime64[D]')):raise ValueError('canonical identifiers')
 read=lambda n:json.loads((root/n).read_text());spec=read('review/CONTROL_SPEC.json');alias=read('review/ALIAS_MAP.json');annual=read('review/tables/annual.json');linked=read('review/tables/linked.json');interval=read('review/tables/intervals.json');diag=read('review/tables/diagnostics.json');summary=read('review/tables/scoring_summary.json');d=c['daily'];e=c['extrema']
 if spec.get('scope')=='synthetic_only':
  if not (root/'SYNTHETIC_ONLY').is_file() or (root/'SYNTHETIC_ONLY').read_text()!='phase5c-synthetic-only-v1\n':raise ValueError('synthetic review marker missing')
  expected=spec['synthetic_expected_2025_hit_counts']
 elif spec.get('scope')=='production' and not (root/'SYNTHETIC_ONLY').exists():expected=[12905,12886,12887]
 else:raise ValueError('invalid review scope')
 check_weights(spec);check_aliases(d,e,alias);metrics(d,e,annual,linked);scores(s['hit_count'],summary,expected);match(e,diag);intervals(d,s['loss_sum'],s['hit_count'],interval)
 bad=copy.deepcopy(spec);bad['weights'][2][4]=0.
 try:check_weights(bad)
 except ValueError:pass
 else:raise ValueError('weight fault accepted')
 bad=copy.deepcopy(alias);next(x for x in bad['records'] if x['origin']=='authenticated_alias_K6')['origin']='injected'
 try:check_aliases(d,e,bad)
 except ValueError:pass
 else:raise ValueError('alias fault accepted')
 bad=d.copy();bad[0,0,0]+=.01
 try:metrics(bad,e,annual,linked)
 except ValueError:pass
 else:raise ValueError('annual axis fault accepted')
 bad=s['hit_count'].copy();bad[731,0]+=1
 try:scores(bad,summary,expected)
 except ValueError:pass
 else:raise ValueError('score denominator fault accepted')
 bad=copy.deepcopy(diag);bad['cells'][0]['trade_summary']['E1']['fills']+=1
 try:match(e,bad)
 except ValueError:pass
 else:raise ValueError('trade count fault accepted')
 with tempfile.TemporaryDirectory(prefix='phase5c-review-tex-') as tmp:
  env=dict(os.environ,SOURCE_DATE_EPOCH='1577836800',FORCE_SOURCE_DATE='1');cmd=['pdflatex','-no-shell-escape','-interaction=nonstopmode','-halt-on-error','-output-directory',tmp,'main.tex'];p=subprocess.run(cmd,cwd=root/'review/thesis',env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=180)
  if p.returncode or 'Overfull \\hbox' in p.stdout or 'Overfull \\vbox' in p.stdout or not (Path(tmp)/'main.pdf').is_file():raise ValueError('independent LaTeX rebuild failed '+p.stdout[-1500:])
 print(json.dumps({'status':'pass_independent_phase5c_synthetic_review' if spec['scope']=='synthetic_only' else 'pass_independent_phase5c_review','annual_accounts':27,'linked_paths':9,'logical_daily_rows':9864,'intervals':36,'draws_per_interval':5000,'fault_injections':'rejected','latex':'rebuilt','limits':'The archive excludes raw quotes, minute forecasts and individual ledgers; it cannot independently reconstruct executions.'},sort_keys=True))
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('usage: offline_verify5c.py EXTRACTED_REVIEW_ROOT')
 verify(Path(sys.argv[1]))
