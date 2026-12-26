"""Independent portable Phase 5B review verifier; no project imports."""
import hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
import numpy as np
POLICIES=('E1','E2','E3','E4','E5','E6','F4','Z6','F6','K4','K6','ACT6','OP','OL')
CONTRASTS=(('SH01','K6','S'),('SH02','F6','S'),('SH03','K6','F6'),('SH04','ACT6','F6'),('SH05','F6','Z6'),('SH06','Z6','F4'),('SH07','F6','F4'),('SH08','K6','K4'),('SH09','F4','OP'),('SH10','F6','OL'))
PARTS=(slice(0,365),slice(365,731),slice(731,1096))
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def manifest(root,m=None):
 root=Path(root).resolve(strict=True);m=json.loads((root/'MANIFEST.json').read_text()) if m is None else m
 if m.get('schema')!='phase5b-review-manifest-v1' or not isinstance(m.get('members'),dict):raise ValueError('review manifest schema')
 if any(p.is_symlink() for p in root.rglob('*')):raise ValueError('symlink in extracted review')
 actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file() and p!=root/'MANIFEST.json'}
 if actual!=set(m['members']):raise ValueError('review manifest membership')
 for name,meta in m['members'].items():
  p=Path(name)
  if p.is_absolute() or '\\' in name or any(x in ('.','..') for x in p.parts):raise ValueError('unsafe review path')
  q=root/p
  if q.is_symlink() or q.resolve()!=q or not q.is_file() or q.stat().st_size!=meta['bytes'] or sha(q)!=meta['sha256']:raise ValueError('review member digest '+name)
 return m
def _num(v):
 v=float(v);return v if np.isfinite(v) else None
def _same(x,y,label,tol=2e-10):
 x=_num(x) if x is not None else None;y=_num(y) if y is not None else None
 if (x is None)!=(y is None) or (x is not None and abs(x-y)>tol):raise ValueError('independent mismatch '+label)
def _sharpe(a,axis):
 a=np.asarray(a,dtype=np.float64);sd=np.std(a,axis=axis,ddof=1)
 with np.errstate(divide='ignore',invalid='ignore'):r=np.sqrt(365)*np.mean(a,axis=axis)/sd
 return np.where((sd>0)&(np.ptp(a,axis=axis)>0)&np.isfinite(r),r,np.nan)
def _terminal(d,e):
 for year,band in enumerate(PARTS):
  for seed in range(3):
   for policy in range(14):
    actual=float(np.prod(1+d[band,seed,policy]));_same(actual,e[year,seed,policy,2],f'year{year} seed{seed} policy{policy}')
   for policy in range(14):
    values=np.prod(1+d[band,:,policy],axis=0)
    if values.shape!=(3,):raise ValueError('annual seed axis was lost')
    for seed in range(3):_same(values[seed],e[year,seed,policy,2],'vectorized annual axis')
def _metrics(d,e,selected,annual,linked):
 _terminal(d,e);am={(r['year'],r['policy']):r for r in annual};lm={r['policy']:r for r in linked}
 if len(am)!=45 or len(lm)!=15:raise ValueError('metric table inventory')
 S=np.empty((1096,3));SE=np.empty((3,3,5))
 for year,band in enumerate(PARTS):S[band]=d[band,:,selected[year]];SE[year]=e[year,:,selected[year],:]
 panel=np.concatenate((d,S[:,:,None]),axis=2);ext=np.concatenate((e,SE[:,:,None,:]),axis=2)
 for year,band in enumerate(PARTS):
  for policy,name in enumerate(POLICIES+('S',)):
   row=am[2023+year,name];seedrows=row['seeds']
   if [v['seed'] for v in seedrows]!=[42,43,44]:raise ValueError('annual seed identity')
   ret=np.prod(1+panel[band,:,policy],axis=0)-1;sh=_sharpe(panel[band,:,policy],0)
   for seed in range(3):
    for field,v in (('gross_return',ret[seed]),('sharpe',sh[seed]),('max_drawdown',ext[year,seed,policy,3]),('turnover',ext[year,seed,policy,4])):_same(seedrows[seed][field],v,'annual '+field)
   _same(row['mean_gross_return'],ret.mean(),'annual mean return');_same(row['mean_sharpe'],sh.mean() if np.isfinite(sh).all() else None,'annual mean sharpe')
   if row['defined_sharpes']!=int(np.isfinite(sh).sum()):raise ValueError('annual Sharpe defined count')
   _same(row['mean_max_drawdown'],ext[year,:,policy,3].mean(),'annual mean drawdown');_same(row['mean_turnover'],ext[year,:,policy,4].mean(),'annual mean turnover')
 capital=np.ones((3,15));peak=capital.copy();dd=np.zeros_like(capital);turn=np.zeros_like(capital)
 for x in ext:
  low,high,terminal,within,t=np.moveaxis(x,-1,0);dd=np.maximum.reduce((dd,within,1-capital*low/peak));peak=np.maximum(peak,capital*high);capital*=terminal;turn+=t
 gross=np.prod(1+panel,axis=0)-1;sh=_sharpe(panel,0)
 if not np.allclose(gross,capital-1,rtol=0,atol=2e-10):raise ValueError('linked terminal wealth')
 for j,name in enumerate(POLICIES+('S',)):
  row=lm[name];seeds=row['seeds']
  if [v['seed'] for v in seeds]!=[42,43,44]:raise ValueError('linked seed identity')
  for field,values in (('gross_return',gross),('sharpe',sh),('max_drawdown',dd),('turnover',turn)):
   for seed in range(3):_same(seeds[seed][field],values[seed,j],'linked '+field)
   x=values[:,j];_same(row['mean'][field],x.mean() if np.isfinite(x).all() else None,'linked mean '+field)
  if row['defined_sharpes']!=int(np.isfinite(sh[:,j]).sum()):raise ValueError('linked Sharpe defined count')
 return panel
def _contrast(sh):
 idx={v:i for i,v in enumerate(POLICIES+('S',))};out={}
 for name,left,right in CONTRASTS:
  diff=sh[...,idx[left]]-sh[...,idx[right]];out[name]=np.where(np.isfinite(diff).all(axis=-1),diff.mean(axis=-1),np.nan)
 return out
def _ll(s,c):
 with np.errstate(divide='ignore',invalid='ignore'):v=s/c
 return np.where((c>0).all(axis=-1),np.mean(v,axis=-1),np.nan)
def _intervals(panel,loss_sum,loss_count,rows):
 if loss_sum.shape!=(1096,3) or loss_count.shape!=(1096,3) or not np.isfinite(loss_sum).all() or np.any(loss_count<0) or not np.all(loss_count==np.floor(loss_count)):raise ValueError('LL01 axes')
 expected={(r['contrast'],r['block_days']):r for r in rows}
 if set(expected)!={(name,L) for name in [x[0] for x in CONTRASTS]+['LL01'] for L in (7,3,14)}:raise ValueError('interval inventory')
 point=_contrast(_sharpe(panel,0));point['LL01']=_ll(loss_sum.sum(0),loss_count.sum(0))
 for length in (7,3,14):
  rng=np.random.default_rng(20261219);draws={name:[] for name in point}
  for _ in range(50):
   blocks=[];offset=0
   for n in (365,366,365):
    starts=rng.integers(0,n-length+1,size=(100,(n+length-1)//length));blocks.append((starts[...,None]+np.arange(length)).reshape(100,-1)[:,:n]+offset);offset+=n
   idx=np.concatenate(blocks,axis=1);v=_contrast(_sharpe(panel[idx],1));v['LL01']=_ll(loss_sum[idx].sum(1),loss_count[idx].sum(1))
   finite=np.isfinite(v['SH07'])&np.isfinite(v['SH05'])&np.isfinite(v['SH06'])
   if np.any(np.abs(v['SH07'][finite]-v['SH05'][finite]-v['SH06'][finite])>1e-10):raise ValueError('L1 decomposition')
   for name in draws:draws[name].append(v[name])
  for name in point:
   sample=np.concatenate(draws[name]);valid=sample[np.isfinite(sample)];limits=np.quantile(valid,[.025,.975],method='linear') if len(valid) else [np.nan,np.nan];rec=expected[name,length]
   _same(rec['estimate'],point[name],name+' point');_same(rec['lower'],limits[0],name+' lower');_same(rec['upper'],limits[1],name+' upper')
   if rec['valid']!=len(valid) or rec['undefined']!=5000-len(valid) or rec['conditional_on_finite']!=(len(valid)!=5000):raise ValueError('interval draw accounting '+name)
def _diagnostics(d):
 cells=d.get('cells',[]);controls=d.get('positive_controls',{})
 if len(cells)!=9 or {(x['fold'],x['seed']) for x in cells}!={(f,e) for f in (1,2,3) for e in (42,43,44)}:raise ValueError('diagnostic cell inventory')
 checks={'screened_bank_minutes':sum(c['reachability']['old_B1']['p20'] for c in cells),'bank1_reachable':sum(c['reachability']['old_B1']['reachable'] for c in cells),'bank1_both_directions':sum(c['reachability']['old_B1']['both_directions'] for c in cells),'screened_observed_hit_rows':sum(c['pairs']['own_p20_hits']['rows'] for c in cells)}
 if checks!={k:controls[k] for k in checks}:raise ValueError('positive control count reconciliation')
 for c in cells:
  for scope in ('all_observed_hits','own_p20_hits','common_p20_hits'):
   if len(c['pairs'][scope]['pairs'])!=15 or len(c['pairs'][scope]['leave_one_out'])!=6:raise ValueError('expert pair inventory')
  for row in c['evaluation_state_support']:
   expected=row['mass']>=100 and row['kish']>=100 and row['upper_mass']>=20 and row['lower_mass']>=20 and row['active_days']>=10
   if row['supported']!=expected:raise ValueError('evaluation support rule')
  for pair in c['matched_pairs'].values():
   if pair['left_fills']!=pair['common_same_side']+pair['simultaneous_opposite']+pair['left_only'] or pair['right_fills']!=pair['common_same_side']+pair['simultaneous_opposite']+pair['right_only']:raise ValueError('trade matching totals')
  for window in ('short','broad'):
   r=c['window_coverage'][window]['new']['observed_hits'];x=r['selection_mass_share'];y=r['selection_and_evaluation_mass_share']
   if x is not None and not 0<=x<=1+1e-12:raise ValueError('coverage range')
   if y is not None and (x is None or not 0<=y<=x+1e-12):raise ValueError('intersection coverage')
def verify(root):
 root=Path(root).resolve(strict=True);manifest(root)
 with np.load(root/'numeric/canonical.npz',allow_pickle=False) as z:a={k:z[k] for k in z.files}
 d=a['daily'];e=a['extrema'];sel=a['selected'];dates=a['dates']
 if d.shape!=(1096,3,14) or e.shape!=(3,3,14,5) or sel.shape!=(3,) or np.any((sel<0)|(sel>=6)) or not np.array_equal(a['seeds'],[42,43,44]) or not np.array_equal(a['policies'],POLICIES) or not np.array_equal(dates,np.arange('2023-01-01','2026-01-01',dtype='datetime64[D]')) or not np.isfinite(d).all() or np.any(d<=-1) or not np.isfinite(e).all():raise ValueError('canonical axes')
 read=lambda name:json.loads((root/'review/tables'/name).read_text())
 annual=read('annual_metrics.json');linked=read('linked_metrics.json');intervals=read('intervals.json');panel=_metrics(d,e,sel,annual,linked);_intervals(panel,a['loss_sum'],a['loss_count'],intervals);_diagnostics(read('diagnostics.json'))
 # Fault injection checks do not alter any extracted file.
 bad=d.copy();bad[0,0,0]+=.01
 try:_terminal(bad,e)
 except ValueError:pass
 else:raise ValueError('injected annual mismatch was accepted')
 toy=np.zeros((4,3,14));toy[:,0,0]=.01;toy[:,1,0]=.02;toy[:,2,0]=.03
 if np.prod(1+toy[:,:,0],axis=0).shape!=(3,) or np.prod(1+toy[:,0],axis=0).shape==(3,):raise ValueError('annual axis regression sentinel')
 m=json.loads((root/'MANIFEST.json').read_text());first=next(iter(m['members']));m['members'][first]['sha256']='0'*64
 try:manifest(root,m)
 except ValueError:pass
 else:raise ValueError('injected receipt fault was accepted')
 with tempfile.TemporaryDirectory(prefix='phase5b-review-tex-') as tmp:
  env=dict(os.environ,SOURCE_DATE_EPOCH='1577836800',FORCE_SOURCE_DATE='1');cmd=['pdflatex','-no-shell-escape','-interaction=nonstopmode','-halt-on-error','-output-directory',tmp,'main.tex'];p=subprocess.run(cmd,cwd=root/'review/thesis',env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=180)
  if p.returncode or 'Overfull \\hbox' in p.stdout or not (Path(tmp)/'main.pdf').is_file():raise ValueError('independent LaTeX rebuild failed '+p.stdout[-1500:])
 print(json.dumps({'status':'pass_independent_offline_review','annual_accounts':126,'linked_accounts':42,'daily_returns':46032,'contrasts':11,'intervals':33,'draws_per_interval':5000,'fault_injections':'rejected','latex':'rebuilt','limits':'No raw quotes, models or individual ledgers are included; replay and feature generation cannot be independently reconstructed from this compact archive.'},sort_keys=True))
if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('usage: offline_verify5b.py EXTRACTED_REVIEW_ROOT')
 verify(Path(sys.argv[1]))
