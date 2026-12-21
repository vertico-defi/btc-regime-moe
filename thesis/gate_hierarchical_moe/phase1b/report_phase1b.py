"""Generate Phase 1B account and paired Sharpe reports from saved replays."""
from pathlib import Path
import hashlib,json,zipfile,datetime as dt,subprocess
import numpy as np,pandas as pd
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent
ARMS=('affine_real','affine_neutral','nonlinear_real','nonlinear_neutral')

def daily(r):
 marks={int(k):float(v) for k,v in r['utc_boundary_equity'].items()};valid={int(k):bool(v) for k,v in r['utc_boundary_valid'].items()};trades=r['trades'];assert abs(1+sum(t['pnl'] for t in trades)-r['equity'])<1e-8
 for day,ok in valid.items():
  if ok:continue
  slot=day*864000
  if any(t['entry_slot']<slot<=t['exit_slot'] for t in trades):raise RuntimeError('unpriced open position at UTC boundary')
  cash=1+sum(t['pnl'] for t in trades if t['exit_slot']<slot)
  if abs(cash-marks[day])>1e-8:raise RuntimeError('cash boundary mismatch')
 out=[]
 for day in sorted(marks):
  if day+1 in marks:out.append(((dt.date(1970,1,1)+dt.timedelta(days=day)).isoformat(),marks[day+1]/marks[day]-1))
 return out

def sharpe(x):
 axis=-3 if x.ndim>=3 else -2;sd=np.std(x,axis=axis,ddof=1)
 with np.errstate(divide='ignore',invalid='ignore'):return np.sqrt(365)*np.mean(x,axis=axis)/np.where(sd>0,sd,np.nan)

def contrast(s):
 return np.stack((s[...,2]-s[...,3],s[...,0]-s[...,1],s[...,2]-s[...,0],s[...,3]-s[...,1],(s[...,2]-s[...,0])-(s[...,3]-s[...,1])),axis=-1)

def main():
 rows=[];days=[];attributions=[]
 for budget in (50,300):
  for fold in (1,2,3):
   for seed in (42,43,44):
    p=P/f'runs/fold{fold}_seed{seed}/budget{budget}'
    for arm in ARMS:
     for mode in ('raw','calibrated'):
      file=p/f'{arm}_{mode}_replay.json';r=json.loads(file.read_text());assert r['complete'] and r['fold']==fold and r['seed']==seed and r['budget']==budget
      d=daily(r);vals=np.array([v for _,v in d]);s=float(sharpe(vals[:,None])[0]) if len(vals)>1 else float('nan');trades=r['trades'];occ=r['occupancy_slots'];total=sum(occ.values())
      rows.append(dict(budget=budget,fold=fold,seed=seed,arm=arm,replay=mode,gross_return=r['gross_compounded'],sharpe=s,max_drawdown=r['maximum_drawdown'],turnover=r['turnover'],trades=len(trades),long_pct=100*occ.get('1',0)/total,flat_pct=100*occ.get('0',0)/total,short_pct=100*occ.get('-1',0)/total,valuation_frequency='100 ms; missing marks flagged'))
      for date,v in d:days.append(dict(budget=budget,fold=fold,seed=seed,arm=arm,replay=mode,date=date,daily_return=v))
      for reason in ('hit','timeout','gap'):
       tr=[x for x in trades if x['reason']==reason];vals=np.array([x['return'] for x in tr],float)
       attributions.append(dict(budget=budget,fold=fold,seed=seed,arm=arm,replay=mode,exit_reason=reason,count=len(tr),mean_gross_bps=float(vals.mean()*10000) if len(vals) else None,additive_log_return=float(np.log1p(vals).sum()) if len(vals) and np.all(vals>-1) else (0. if not len(vals) else None)))
      print('REPORT_READ',budget,fold,seed,arm,mode,flush=True)
 out=P/'review';out.mkdir(exist_ok=True);metrics=pd.DataFrame(rows);df=pd.DataFrame(days);assert len(metrics)==144 and not df.duplicated(['budget','fold','seed','arm','replay','date']).any();metrics.to_csv(out/'metrics.csv',index=False);df.to_csv(out/'daily_returns.csv',index=False);pd.DataFrame(attributions).to_csv(out/'trade_attribution.csv',index=False)
 comparisons=[];names=['neural real minus neutral','affine real minus neutral','neural minus affine real','neural minus affine neutral','interaction']
 for budget in (50,300):
  for mode in ('raw','calibrated'):
   blocks=[]
   for fold in (1,2,3):
    arrays=[];idx=None
    for arm in ARMS:
     q=df[(df.budget==budget)&(df.fold==fold)&(df.replay==mode)&(df.arm==arm)].pivot(index='date',columns='seed',values='daily_return').sort_index();assert list(q.columns)==[42,43,44] and q.notna().all().all()
     if idx is None:idx=q.index
     assert idx.equals(q.index);arrays.append(q.to_numpy())
    assert np.all(np.diff(pd.to_datetime(idx).values).astype('timedelta64[D]').astype(int)==1);blocks.append(np.stack(arrays,axis=-1))
   point=contrast(sharpe(np.concatenate(blocks,axis=0))).mean(axis=0)
   for width in (3,7,14,28):
    rng=np.random.default_rng(20261218);samples=[]
    for _ in range(50):
     selected=[]
     for a in blocks:
      n=len(a);starts=rng.integers(0,n-width+1,size=(100,(n+width-1)//width));ii=(starts[:,:,None]+np.arange(width)).reshape(100,-1)[:,:n];selected.append(a[ii])
     samples.append(contrast(sharpe(np.concatenate(selected,axis=1))).mean(axis=1))
    samples=np.concatenate(samples)
    for i,name in enumerate(names):
     q=samples[:,i];ok=np.isfinite(q);comparisons.append(dict(budget=budget,replay=mode,block_days=width,contrast=name,estimate=float(point[i]) if np.isfinite(point[i]) else None,lower=float(np.quantile(q[ok],.025)) if ok.any() else None,upper=float(np.quantile(q[ok],.975)) if ok.any() else None,valid=int(ok.sum()),undefined=int((~ok).sum())))
 result=pd.DataFrame(comparisons);result.to_csv(out/'paired_comparisons.csv',index=False);(out/'paired_comparisons.tex').write_text(result.to_latex(index=False,na_rep='--'))
 fig,ax=plt.subplots(figsize=(8,5));q=result[(result.block_days==7)&(result.replay=='calibrated')];ax.axvline(0,color='black',lw=.8)
 for i,r in enumerate(q.itertuples()):
  if pd.notna(r.estimate) and pd.notna(r.lower):ax.errorbar(r.estimate,i,xerr=[[max(0,r.estimate-r.lower)],[max(0,r.upper-r.estimate)]],fmt='o')
 ax.set_yticks(range(len(q)),[f'{r.budget}: {r.contrast}' for r in q.itertuples()],fontsize=7);ax.set_xlabel('Annualized Sharpe difference');fig.tight_layout();fig.savefig(out/'comparisons.pdf');fig.savefig(out/'comparisons.png',dpi=180);plt.close(fig)
 (out/'README.md').write_text('# Retrospective Phase 1B\n\nGross midpoint fills and synthetic shorts are idealized; no fresh confirmation. See metrics and paired_comparisons. Additional calibration, entry-overlap and trade-attribution diagnostics require independent verification before thesis use.\n')
 (out/'methodology_and_results.tex').write_text('\\documentclass{article}\n\\usepackage{booktabs,graphicx}\n\\begin{document}\n\\section*{Retrospective Gate Phase 1B}\nFrozen Phase 1 heads were combined by independently fitted affine and nonlinear gates, using real or neutral reversion. Training used B, calibration C, and evaluation E; gross midpoint execution and synthetic shorts are idealized.\\par\n\\input{paired_comparisons.tex}\n\\end{document}\n')
 try:subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error','methodology_and_results.tex'],cwd=out,check=True,stdout=subprocess.DEVNULL)
 except (FileNotFoundError,subprocess.CalledProcessError) as ex:(out/'latex_error.txt').write_text(str(ex))
 files=[p for p in P.rglob('*') if p.is_file() and ('runs/' in str(p.relative_to(P)) or str(p.relative_to(P)).startswith(('review/','results/','logs/')) or p.suffix in ('.py','.md','.json')) and '__pycache__' not in p.parts];target=P/'phase1b_review.zip';manifest=[]
 with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
  for p in files:
   rel=str(p.relative_to(P));h=hashlib.sha256(p.read_bytes()).hexdigest();manifest.append({'path':rel,'size':p.stat().st_size,'sha256':h});z.write(p,rel)
  z.writestr('MANIFEST.json',json.dumps(manifest,indent=2))
 with zipfile.ZipFile(target) as z:
  if z.testzip():raise RuntimeError('archive integrity failed')
  for r in manifest:
   if hashlib.sha256(z.read(r['path'])).hexdigest()!=r['sha256']:raise RuntimeError('archive hash mismatch '+r['path'])
 h=hashlib.sha256();
 with target.open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 print('ARCHIVE_VERIFIED',target,h.hexdigest(),target.stat().st_size,flush=True)
if __name__=='__main__':main()
