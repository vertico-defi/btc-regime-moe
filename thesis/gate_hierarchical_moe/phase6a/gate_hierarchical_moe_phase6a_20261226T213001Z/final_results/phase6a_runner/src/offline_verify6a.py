"""Standalone compact-review verifier; no project imports or raw data."""
import copy,hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
POLICIES=('G','GC','H','S','P');PARTS=(slice(0,365),slice(365,731),slice(731,1096));PAIRS=(('P-G',4,0),('P-GC',4,1),('GC-G',1,0),('H-G',2,0),('S-G',3,0),('S-H',3,2),('P-S',4,3))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def manifest(root):
 m=json.loads((root/'MANIFEST.json').read_text())
 if m.get('schema')!='phase6a-review-manifest-v1':raise ValueError('manifest schema')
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
 with np.errstate(divide='ignore',invalid='ignore'):q=np.sqrt(365)*np.mean(x,axis=axis)/sd
 return np.where((sd>0)&(np.ptp(x,axis=axis)>0)&np.isfinite(q),q,np.nan)
def metrics(d,e,annual,linked):
 if d.shape!=(1096,3,5) or e.shape!=(3,3,5,5) or not np.isfinite(d).all() or not np.isfinite(e).all() or np.any(d<=-1):raise ValueError('canonical axes')
 am={(x['year'],x['seed'],x['policy']):x for x in annual};lm={(x['seed'],x['policy']):x for x in linked}
 if len(am)!=45 or len(lm)!=15:raise ValueError('metric inventory')
 for yi,sl in enumerate(PARTS):
  for si,seed in enumerate((42,43,44)):
   for pi,name in enumerate(POLICIES):
    row=am[2023+yi,seed,name];v=d[sl,si,pi];end=np.prod(1+v);close(end,e[yi,si,pi,2],'annual wealth')
    for key,value in (('gross_return',end-1),('sharpe',sharpe(v,0)),('max_drawdown',e[yi,si,pi,3]),('turnover',e[yi,si,pi,4])):close(row[key],value,'annual '+key)
 for si,seed in enumerate((42,43,44)):
  for pi,name in enumerate(POLICIES):
   cap=peak=1.;dd=turn=0.
   for lo,hi,end,inner,tr in e[:,si,pi]:dd=max(dd,inner,1-cap*lo/peak);peak=max(peak,cap*hi);cap*=end;turn+=tr
   v=d[:,si,pi];gross=np.prod(1+v)-1;close(gross,cap-1,'linked wealth');row=lm[seed,name]
   for key,value in (('gross_return',gross),('sharpe',sharpe(v,0)),('max_drawdown',dd),('turnover',turn)):close(row[key],value,'linked '+key)
def supports(fits,spec):
 if len(fits)!=3 or spec['policy_order']!=list(POLICIES) or len(spec['alphas'])!=3 or not np.allclose(spec['equal_weights'],np.full(6,1/6),rtol=0,atol=0):raise ValueError('policy specification')
 for fi,fit in enumerate(fits):
  alpha=fit['alpha']['alpha']
  if not 0<=alpha<=1 or alpha!=spec['alphas'][fi]:raise ValueError('confidence coefficient')
  gg=np.asarray(fit['global']);hard=np.asarray(fit['hard']);soft=np.asarray(fit['soft']);pool=np.asarray(fit['pooled']);rho=np.asarray(fit['rho']);records=fit['support_records']
  if gg.shape!=(6,) or any(x.shape!=(6,6) for x in (hard,soft,pool,rho)) or len(records)!=78 or np.any((gg<0)|(gg>2)) or np.any((hard<0)|(hard>2)) or np.any((soft<0)|(soft>2)):raise ValueError('fit shapes')
  indexed={(r['kind'],r['expert'],r['state']):r for r in records}
  if len(indexed)!=78:raise ValueError('support identity')
  for j in range(6):
   gr=indexed['G',j+1,None];gs=gr['support']['supported']
   for kind,states in (('G',[None]),('H',range(6)),('S',range(6))):
    for k in states:
     rec=indexed[kind,j+1,k];s=rec['support'];fail=[]
     for name,ok in (('scale',fit['scale_active_hits'][j]>0),('mass',s['mass']>=100),('kish',s['kish']>=100),('upper',s['upper_mass']>=20),('lower',s['lower_mass']>=20),('dates',s['weighted_dates']>=10),('nonoverlap',s['nonoverlap']>=20)):
      if not ok:fail.append(name)
     if fail!=s['failures'] or s['supported']!= (not fail):raise ValueError('support classification')
     reason='supported' if s['supported'] and (kind=='G' or gs) else ('global_unsupported' if kind=='G' or not gs else 'local_unsupported')
     if rec['reason']!=reason or (rec['fit'] is None)!=(reason!='supported'):raise ValueError('support fallback reason')
     if kind=='G':close(gg[j],rec['fit']['gain'] if rec['fit'] else 0,'global gain',0)
     else:
      value=(hard if kind=='H' else soft)[j,k];close(value,rec['fit']['gain'] if rec['fit'] else gg[j],'local gain',0)
      if kind=='S':
       r=s['effective_dates']/(s['effective_dates']+30) if rec['fit'] else 0.;close(rho[j,k],r,'pooling weight',1e-14);close(pool[j,k],gg[j]+r*(value-gg[j]),'pooled gain',1e-14)
def scores(counts,summary):
 if counts.shape!=(1096,3) or np.any(counts<0) or not np.all(counts==np.floor(counts)) or len(summary['cells'])!=9:raise ValueError('score denominator axes')
 for c in summary['cells']:
  if int(counts[PARTS[c['fold']-1],c['seed']-42].sum())!=c['screened_hits']:raise ValueError('score count mismatch')
def matching(e,diag):
 if len(diag['cells'])!=9:raise ValueError('matching inventory')
 for cell in diag['cells']:
  y=cell['fold']-1;k=cell['seed']-42
  for j,p in enumerate(POLICIES):
   if abs(float(e[y,k,j,4])-2*cell['account_summaries'][p]['fills'])>2e-10:raise ValueError('trade turnover mismatch')
  for x in cell['pairs'].values():
   if x['left_fills']!=x['common_same_side']+x['simultaneous_opposite']+x['left_only'] or x['right_fills']!=x['common_same_side']+x['simultaneous_opposite']+x['right_only']:raise ValueError('trade matching conservation')
def intervals(d,s,c,rows):
 expected={(r['metric'],r['contrast'],r['block_days']):r for r in rows}
 if len(expected)!=42:raise ValueError('interval inventory')
 for length in (7,3,14):
  rng=np.random.default_rng(20261219);draws={(m,n):[] for m in ('sharpe','log_loss') for n,_,_ in PAIRS}
  for _ in range(50):
   chunks=[];offset=0
   for n in (365,366,365):
    start=rng.integers(0,n-length+1,size=(100,(n+length-1)//length));chunks.append((start[...,None]+np.arange(length)).reshape(100,-1)[:,:n]+offset);offset+=n
   ix=np.concatenate(chunks,axis=1);sh=sharpe(d[ix],1);den=c[ix].sum(1);total=s[ix].sum(1)
   with np.errstate(divide='ignore',invalid='ignore'):ll=np.where(den[:,:,None]>0,total/den[:,:,None],np.nan)
   for name,l,r in PAIRS:
    for metric,v in (('sharpe',sh),('log_loss',ll)):
     diff=v[:,:,l]-v[:,:,r];draws[metric,name].append(np.where(np.isfinite(diff).all(axis=1),diff.mean(axis=1),np.nan))
  sh=sharpe(d[None],1);den=c.sum(0);total=s.sum(0)
  with np.errstate(divide='ignore',invalid='ignore'):ll=np.where(den[:,None]>0,total/den[:,None],np.nan)[None]
  for metric,v in (('sharpe',sh),('log_loss',ll)):
   for name,l,r in PAIRS:
    diff=v[0,:,l]-v[0,:,r];point=float(diff.mean()) if np.isfinite(diff).all() else None;sample=np.concatenate(draws[metric,name]);valid=sample[np.isfinite(sample)];q=np.quantile(valid,[.025,.975],method='linear') if len(valid) else [None,None];row=expected[metric,name,length]
    for field,value in (('estimate',point),('lower',q[0]),('upper',q[1])):close(row[field],value,'interval '+field,1e-10)
    if row['attempted']!=5000 or row['defined']!=len(valid) or row['missing']!=5000-len(valid):raise ValueError('bootstrap counts')
def verify(root):
 root=Path(root).resolve(strict=True);manifest(root)
 provenance=json.loads((root/'EXPORT_PROVENANCE.json').read_text());design=json.loads((root/'DESIGN_FROZEN.json').read_text());code=json.loads((root/'CODE_MANIFEST.json').read_text())
 if provenance['PROTOCOL.md']['original_sha256']!=design['protocol_sha256'] or provenance['CODE_MANIFEST.json']['original_sha256']!=design['code_manifest_sha256']:raise ValueError('original protocol or code manifest binding')
 for name,want in code.items():
  target=('source/'+Path(name).name) if name.startswith('phase6a_runner/') else name
  if target not in provenance or provenance[target]['original_sha256']!=want or provenance[target]['archive_sha256']!=sha(root/target):raise ValueError('source provenance '+name)
 with np.load(root/'numeric/canonical.npz',allow_pickle=False) as z:c={k:z[k] for k in z.files}
 with np.load(root/'numeric/scoring.npz',allow_pickle=False) as z:s={k:z[k] for k in z.files}
 if not np.array_equal(c['seeds'],[42,43,44]) or list(c['policies'])!=list(POLICIES) or not np.array_equal(c['dates'],np.arange('2023-01-01','2026-01-01',dtype='datetime64[D]')):raise ValueError('canonical identifiers')
 read=lambda n:json.loads((root/n).read_text());spec=read('review/CONTROL_SPEC.json');fits=read('review/tables/fits.json');annual=read('review/tables/annual.json');linked=read('review/tables/linked.json');ii=read('review/tables/intervals.json');diag=read('review/tables/diagnostics.json');summary=read('review/tables/scoring_summary.json');d=c['daily'];e=c['extrema']
 if spec.get('scope')=='synthetic_only':
  if not (root/'SYNTHETIC_ONLY').is_file() or (root/'SYNTHETIC_ONLY').read_text()!='phase6a-synthetic-only-v1\n':raise ValueError('synthetic marker')
 elif spec.get('scope')!='production' or (root/'SYNTHETIC_ONLY').exists():raise ValueError('review scope')
 supports(fits,spec);metrics(d,e,annual,linked);scores(s['hit_count'],summary);matching(e,diag);intervals(d,s['loss_sum'],s['hit_count'],ii)
 bad=d.copy();bad[0,0,0]+=.01
 try:metrics(bad,e,annual,linked)
 except ValueError:pass
 else:raise ValueError('year axis mutation accepted')
 bad=e.copy();bad[1,2,4,2]+=.01
 try:metrics(d,bad,annual,linked)
 except ValueError:pass
 else:raise ValueError('policy axis mutation accepted')
 bad=copy.deepcopy(fits);bad[0]['alpha']['alpha']=(bad[0]['alpha']['alpha']+.1)%1.
 try:supports(bad,spec)
 except ValueError:pass
 else:raise ValueError('confidence mutation accepted')
 bad=copy.deepcopy(fits);next(x for x in bad[0]['support_records'] if x['kind']=='S')['reason']='injected'
 try:supports(bad,spec)
 except ValueError:pass
 else:raise ValueError('fallback mutation accepted')
 bad=s['hit_count'].copy();bad[0,0]+=1
 try:scores(bad,summary)
 except ValueError:pass
 else:raise ValueError('denominator mutation accepted')
 bad=copy.deepcopy(diag);bad['cells'][0]['account_summaries']['G']['fills']+=1
 try:matching(e,bad)
 except ValueError:pass
 else:raise ValueError('trade total mutation accepted')
 with tempfile.TemporaryDirectory(prefix='phase6a-review-tex-') as tmp:
  env=dict(os.environ,SOURCE_DATE_EPOCH='1577836800',FORCE_SOURCE_DATE='1');cmd=['pdflatex','-no-shell-escape','-interaction=nonstopmode','-halt-on-error','-output-directory',tmp,'main.tex'];p=subprocess.run(cmd,cwd=root/'review/thesis',env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=180)
  if p.returncode or 'Overfull \\hbox' in p.stdout or 'Overfull \\vbox' in p.stdout or not (Path(tmp)/'main.pdf').is_file():raise ValueError('independent LaTeX rebuild failed '+p.stdout[-1500:])
 print(json.dumps({'status':'pass_independent_phase6a_synthetic_review' if spec['scope']=='synthetic_only' else 'pass_independent_phase6a_review','annual_accounts':45,'linked_paths':15,'logical_daily_rows':16440,'intervals':42,'draws_per_interval':5000,'fault_injections':'rejected','latex':'rebuilt','limits':'The archive excludes raw quotes, minute forecasts and individual ledgers; it cannot independently reconstruct executions or the raw-data fit.'},sort_keys=True))
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('usage: offline_verify6a.py EXTRACTED_REVIEW_ROOT')
 verify(Path(sys.argv[1]))
