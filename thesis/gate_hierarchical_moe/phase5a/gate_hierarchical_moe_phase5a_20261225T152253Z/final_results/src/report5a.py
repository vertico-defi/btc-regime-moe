"""Generate Phase 5A reports from locked aggregate outputs, without selection."""
import json,os,subprocess,tempfile
from pathlib import Path
import numpy as np
import annual_lock5a,hmmfit5a,linked5a

def read(p):
 p=Path(p)
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing report input '+str(p))
 return json.loads(p.read_text())
def put(path,text):hmmfit5a._write_once(path,text.encode())
def fmt(v):return 'undefined' if v is None or not np.isfinite(v) else f'{float(v):.4f}'
def clean(v):
 if isinstance(v,dict):return {str(k):clean(x) for k,x in v.items()}
 if isinstance(v,(list,tuple)):return [clean(x) for x in v]
 if isinstance(v,np.ndarray):return clean(v.tolist())
 if isinstance(v,(float,np.floating)):return float(v) if np.isfinite(v) else None
 if isinstance(v,np.integer):return int(v)
 return v
def _json(path,value):put(path,json.dumps(clean(value),sort_keys=True,allow_nan=False,indent=2)+'\n')

def run(root,design,guard,*,fixture_lock=None):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('report requires resource guard')
 synthetic=False
 if fixture_lock is not None:
  import receipt5a
  production=Path.home()/'TradingUni/experiments/gate_hierarchical_moe_phase5a_20261225T152253Z'
  if production/'tmp' not in root.parents or receipt5a._scope(root)!='synthetic' or not callable(fixture_lock):raise ValueError('fixture lock forbidden in production')
  lock=fixture_lock(root,design);synthetic=True
 else:lock=annual_lock5a.verify(root,design,guard)
 analysis=read(root/'analysis/COMMIT.json');diag=read(root/'review/diagnostics/AGGREGATE.json');intervals=read(root/'analysis/intervals.json');matrices=read(root/'analysis/matrices.json')
 if analysis.get('status')!='pass' or analysis.get('annual_lock_sha256')!=lock['sha256'] or diag.get('status')!='pass_post_lock_diagnostics' or diag.get('annual_lock_sha256')!=lock['sha256'] or len(intervals)!=30:raise ValueError('report prerequisites')
 with np.load(root/'analysis/RESULTS.npz',allow_pickle=False) as z:daily=z['daily'];ext=z['extrema'];dates=z['dates']
 if not np.array_equal(dates,linked5a.DATES):raise ValueError('report daily clock')
 metrics=linked5a.economics(daily,ext);rows=[];paths=[];off=~np.eye(3,dtype=bool)
 for i,e in enumerate((42,43,44)):
  for j,g in enumerate((42,43,44)):
   for ci,condition in enumerate(('X1','X1H')):
    for ai,arm in enumerate(('A','N')):paths.append({'e':e,'g':g,'condition':condition,'arm':arm,**{n:(float(v[i,j,ci,ai]) if np.isfinite(v[i,j,ci,ai]) else None) for n,v in metrics.items()}})
 for ci,condition in enumerate(('X1','X1H')):
  for ai,arm in enumerate(('A','N')):
   for group,mask in (('all',np.ones((3,3),bool)),('off_diagonal',off),('diagonal',~off)):
    row={'condition':condition,'arm':arm,'group':group,'paths':int(mask.sum())}
    for name,value in metrics.items():
     a=value[:,:,ci,ai][mask];finite=a[np.isfinite(a)];row[name]=float(finite.mean()) if len(finite)==len(a) else None;row[name+'_undefined']=int(len(a)-len(finite))
    rows.append(row)
 yearly=[]
 descriptive={'yearly_contrasts':{},'leave_one_year_out':{},'leave_one_seed_out':{}}
 def contrast_matrices(sh):
  a,n,ah,nh=(sh[...,i,j] for i,j in ((0,0),(0,1),(1,0),(1,1)));return {'DH':nh-ah,'D0':n-a,'GN':nh-n,'GA':ah-a,'I':(nh-ah)-(n-a)}
 for f,band in enumerate(linked5a.PARTS):
  d=daily[band];e=ext[f];sr=linked5a.paired5a.sharpe(d,0)
  descriptive['yearly_contrasts'][str(2023+f)]=contrast_matrices(sr)
  keep=np.r_[np.arange(0,band.start),np.arange(band.stop,1096)];descriptive['leave_one_year_out'][str(2023+f)]=contrast_matrices(linked5a.paired5a.sharpe(daily[keep],0))
  for ci,c in enumerate(('X1','X1H')):
   for ai,a in enumerate(('A','N')):
    annual_return=np.prod(1+d[:,:,ci,ai],axis=0)-1;yearly.append({'year':2023+f,'condition':c,'arm':a,'gross_return':float(np.mean(annual_return)),'sharpe':float(np.mean(sr[:,:,ci,ai])) if np.isfinite(sr[:,:,ci,ai]).all() else None,'max_drawdown':float(np.mean(e[:,:,ci,ai,3])),'turnover':float(np.mean(e[:,:,ci,ai,4]))})
 for name,m in matrices.items():
  a=np.asarray(m,dtype=np.float64);descriptive['leave_one_seed_out'][name]={'upstream':{str(seed):float(np.mean(np.delete(a,i,axis=0))) if np.isfinite(np.delete(a,i,axis=0)).all() else None for i,seed in enumerate((42,43,44))},'gate':{str(seed):float(np.mean(np.delete(a,i,axis=1))) if np.isfinite(np.delete(a,i,axis=1)).all() else None for i,seed in enumerate((42,43,44))}}
 by={(r['contrast'],r['block_days']):r for r in intervals};primary=by['DH_all',7]
 if set(by)!={(n,L) for n in ('DH_all','DH_off','D0_all','D0_off','GN_all','GN_off','GA_all','GA_off','I_all','I_off') for L in (7,3,14)}:raise ValueError('report contrast registry')
 review=root/'review';tables=review/'tables';fig=review/'figures';thesis=review/'thesis'
 for p in (tables,fig,thesis):(p).mkdir(parents=True,mode=0o700,exist_ok=True)
 numeric=review/'numeric';numeric.mkdir(parents=True,mode=0o700,exist_ok=True);target=numeric/'canonical.npz'
 if target.exists():
  with np.load(target,allow_pickle=False) as z:
   if not np.array_equal(z['daily'],daily) or not np.array_equal(z['extrema'],ext) or not np.array_equal(z['dates'],dates):raise ValueError('existing compact numerical cube differs')
 else:
  fd,tmp=tempfile.mkstemp(dir=numeric,prefix='.cube-',suffix='.npz')
  try:
   with os.fdopen(fd,'wb') as f:np.savez_compressed(f,daily=daily,extrema=ext,dates=dates);f.flush();os.fsync(f.fileno())
   os.link(tmp,target)
  finally:Path(tmp).unlink(missing_ok=True)
 _json(tables/'linked_metrics.json',rows);_json(tables/'linked_paths.json',paths);_json(tables/'annual_metrics.json',yearly);_json(tables/'intervals.json',intervals);_json(tables/'matrices.json',matrices);_json(tables/'descriptive.json',descriptive)
 for name in ('states','expert_banks','routing_room','trade_matching','trade_summary','predecessor_diversity_control'):_json(tables/(name+'.json'),diag[name])
 fit=[]
 for k in __import__('keys5a').KEYS:
  if k.inherited:continue
  m=read(root/'models'/k.name/'COMMIT.json');fit.append({'key':k.name,'fold':k.fold,'upstream_seed':k.e,'gate_seed':k.g,'arm':k.arm,'best_epoch':m['best_epoch'],'final_epoch':m['final_epoch'],'history':m['history']})
 if len(fit)!=54:raise ValueError('fit history inventory')
 _json(tables/'gate_fit_histories.json',fit)
 _json(tables/'hmm_attempts.json',[read(root/'hmm'/f'fold{f}'/'SELECTED.json') for f in (1,2,3)])
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 def save(name):
  plt.tight_layout();plt.savefig(fig/(name+'.pdf'),bbox_inches='tight');plt.close()
 plt.figure(figsize=(9,2));plt.axis('off');plt.text(.02,.58,'price emissions → causal 6-state HMM → q',fontsize=12);plt.text(.02,.16,'B1 experts (4) + price context + q → gate (4 weights) → p → p20 trading',fontsize=10);save('information_flow')
 for row in diag['states']:
  f=row['fold'];mu=np.asarray(row['standardized_emission_mean']);P=np.asarray(row['transition'])
  plt.figure(figsize=(6,3));plt.plot(np.arange(1,7),mu[:,0],'o-',label='log volatility');plt.plot(np.arange(1,7),mu[:,1],'o-',label='displacement');plt.xlabel('Fold-specific statistical state');plt.legend();save(f'state_profiles_fold{f}')
  plt.figure(figsize=(5,4));plt.imshow(P,vmin=0,vmax=1,cmap='viridis');plt.colorbar(label='Transition probability');plt.xlabel('Next state');plt.ylabel('Previous state');save(f'transition_fold{f}')
  occ=np.array([[s['occupancy_share'] for s in b['states']] for b in row['blocks']]);plt.figure(figsize=(7,3));plt.imshow(occ,aspect='auto',vmin=0,vmax=1);plt.yticks(range(len(row['blocks'])),[b['block'] for b in row['blocks']]);plt.xticks(range(6),range(1,7));plt.colorbar(label='Posterior occupancy');save(f'occupancy_fold{f}')
  plt.figure(figsize=(7,3));plt.plot([b['mean_entropy'] for b in row['blocks']],marker='o',label='entropy');plt.plot([b['mean_effective_state_count'] for b in row['blocks']],marker='o',label='effective states');plt.xticks(range(len(row['blocks'])),[b['block'] for b in row['blocks']],rotation=25);plt.legend();save(f'uncertainty_fold{f}')
  state_rows=[s for bank in diag['expert_banks'] if bank['fold']==f for s in bank['states'] if s['screen']=='all'];matrix=np.full((6,4),np.nan)
  for k in range(6):
   for j in range(4):
    vals=[r['expert_log_loss'][j] for r in state_rows if r['state']==k and r['expert_log_loss'][j] is not None];matrix[k,j]=np.mean(vals) if vals else np.nan
  plt.figure(figsize=(5,4));plt.imshow(matrix,aspect='auto');plt.yticks(range(6),range(1,7));plt.xticks(range(4),['E1','E2','E3','E4']);plt.colorbar(label='State-weighted log loss');plt.xlabel('Expert');plt.ylabel('Fold-specific state');
  for k in range(6):
   if not all(r['supported'] for r in state_rows if r['state']==k):plt.text(3.35,k,'*',ha='center',va='center',color='red')
  plt.title('* = at least one bank has limited support');save(f'expert_state_fold{f}')
 plt.figure(figsize=(8,3));room=diag['routing_room'];plt.hist([r['reachable']/r['p20'] for r in room if r['p20']],bins=20);plt.xlabel('Reachable fraction of p20 origins');plt.ylabel('Matched gate comparisons');save('decision_reachability')
 plt.figure(figsize=(8,3));plt.hist([r['best_epoch'] for r in fit],bins=25);plt.xlabel('Selected gate epoch');plt.ylabel('Count');save('training_stability')
 for name in ('DH','D0','GN','GA','I'):
  plt.figure(figsize=(4.5,4));a=np.array(matrices[name],dtype=float);bound=max(float(np.nanmax(abs(a))),1e-12);plt.imshow(a,cmap='coolwarm',vmin=-bound,vmax=bound);plt.xticks(range(3),(42,43,44));plt.yticks(range(3),(42,43,44));plt.xlabel('Gate seed');plt.ylabel('Upstream seed');plt.colorbar(label='Linked Sharpe difference');save('matrix_'+name)
 labels=['DH_all','GN_all','GA_all','I_all'];vals=[by[x,7] for x in labels];plt.figure(figsize=(7,3));
 for i,r in enumerate(vals):
  if all(r[x] is not None for x in ('estimate','lower','upper')):plt.plot([r['lower'],r['upper']],[i,i],'-k');plt.plot(r['estimate'],i,'o')
 plt.axvline(0,color='grey',linewidth=.8);plt.yticks(range(len(labels)),labels);plt.xlabel('Paired linked Sharpe difference; 95% interval');save('intervals')
 plt.figure(figsize=(8,3));
 for ci,c in enumerate(('X1','X1H')):
  for ai,a in enumerate(('A','N')):plt.plot(np.cumprod(1+daily[:,:, :,ci,ai],axis=0).mean(axis=(1,2)),label=c+' '+a)
 plt.legend();plt.xlabel('UTC day from 2023-01-01');plt.ylabel('Mean linked gross wealth');save('linked_wealth')
 plt.figure(figsize=(8,3));
 for ci,c in enumerate(('X1','X1H')):
  for ai,a in enumerate(('A','N')):
   wealth=np.concatenate((np.ones((1,3,3)),np.cumprod(1+daily[:,:,:,ci,ai],axis=0)),axis=0);draw=1-wealth/np.maximum.accumulate(wealth,axis=0);plt.plot(draw.mean(axis=(1,2)),label=c+' '+a)
 plt.legend();plt.xlabel('UTC day');plt.ylabel('Mean midnight drawdown (display only)');save('linked_drawdown')
 plt.figure(figsize=(8,3));
 for c in ('X1','X1H'):
  for a in ('A','N'):
   rr=[x for x in yearly if x['condition']==c and x['arm']==a];plt.plot([x['year'] for x in rr],[x['max_drawdown'] for x in rr],marker='o',label=c+' '+a)
 plt.legend();plt.xticks([2023,2024,2025]);plt.ylabel('Mean fine-grid max drawdown');save('annual_risk')
 selected=[r for r in rows if r['group']=='all'];lines=['# Phase 5A causal regime information','',f"Primary DH_all (7-day blocks): {fmt(primary['estimate'])}, 95% interval [{fmt(primary['lower'])}, {fmt(primary['upper'])}], {primary['valid']} valid draws.",'','Retrospective development on 2023–2025; intervals condition on fitted models and shared historical dates. Returns are gross, zero-cost, no funding, and midpoint-based. Statistical HMM states are fold-specific and are not causal market labels. HMM representation, memory and gate capacity change together.','','| Condition | Gate | Mean gross return | Linked Sharpe | Fine-grid maximum drawdown | Turnover |','|---|---|---:|---:|---:|---:|']
 for r in selected:lines.append(f"| {r['condition']} | {r['arm']} | {fmt(r['gross_return'])} | {fmt(r['sharpe'])} | {fmt(r['max_drawdown'])} | {fmt(r['turnover'])} |")
 lines+=['','## Registered seven-day comparisons','','| Contrast | Estimate | Lower | Upper | Valid | Undefined |','|---|---:|---:|---:|---:|---:|']
 for name in ('DH_all','DH_off','D0_all','D0_off','GN_all','GN_off','GA_all','GA_off','I_all','I_off'):
  r=by[name,7];lines.append(f"| {name} | {fmt(r['estimate'])} | {fmt(r['lower'])} | {fmt(r['upper'])} | {r['valid']} | {r['undefined']} |")
 lines+=['','## Interpretation and limitations','','The primary comparison is the nonlinear-minus-affine gap with the same HMM inputs. GN and GA separately measure changes against the corresponding inherited price-only gates; I is their difference. An interaction may reflect changes in either arm. Six states and the shared historical support were prespecified, and no new expert or breakout model was trained. State-specific expert rankings were sealed using B-validation before E trading. The common support inherits the earlier L1-availability restrictions even though L1 is not an input here.','', 'Full matrices, state-support flags, preselected expert scores, decision reachability, trade matching, annual risk, source limitations and all 30 intervals are in the accompanying machine-readable tables. The midnight drawdown figure is illustrative; reported maximum drawdown uses fine-grid annual extrema.']
 put(review/'REPORT.md','\n'.join(lines)+'\n')
 put(review/'FEATURE_DICTIONARY.md','# Compact review dictionary\n\n`numeric/canonical.npz`: daily float64 returns indexed [UTC day,e,g,condition,arm], seeds 42/43/44, conditions X1/X1H, arms A/N; extrema indexed [year,e,g,condition,arm,(low,high,terminal,worst intraday drawdown,turnover)]. State identifiers are local to each fold. `routing_room.json` contains aggregated counts; no minute-level forecasts are included.\n')
 put(review/'REPRODUCE.md','# Independent compact review\n\nRun `python3 -I -B offline_verify5a.py` in an isolated extracted archive with the numerical and TeX dependencies. The verifier checks linked metrics, registered paired bootstrap intervals, routing and matching count consistency and rebuilds the PDF. Source prices, labels, checkpoints and individual executions are intentionally excluded and cannot be independently reconstructed from this compact archive.\n')
 _json(review/'PROVENANCE.json',{'design_sha256':design,'annual_lock_sha256':lock['sha256'],'analysis_sha256':hmmfit5a.sha(root/'analysis/COMMIT.json'),'diagnostics_sha256':hmmfit5a.sha(root/'review/diagnostics/AGGREGATE.json'),'data_cutoff_utc':'2026-01-01T00:00:00Z exclusive'})
 def esc(s):return str(s).replace('\\',r'\textbackslash{}').replace('_',r'\_').replace('%',r'\%').replace('&',r'\&')
 tex=[r'\section{Causal regime context and experts}',r'The same four frozen experts were combined by affine and nonlinear gates, with and without six causally filtered HMM probabilities. The primary comparison is the linked Sharpe gap between the two HMM-informed gates. Three fixed HMM starts were fitted per fold on A-fit only; B-validation selected gates and C supplied scoring-only calibration. E trading used raw direction probabilities and the inherited p20 policy.',f"The seven-day paired estimate was {fmt(primary['estimate'])}, with 95\\% interval [{fmt(primary['lower'])}, {fmt(primary['upper'])}] ({primary['valid']} valid draws). All results are retrospective, gross and conditional on fixed models; the HMM is descriptive and its state numbers are not matched across folds.",r'\begin{table}[htbp]\centering\small\begin{tabular}{llrrrr}\hline',r'Condition & Gate & Return & Sharpe & Max DD & Turnover \\ \hline']
 for r in selected:tex.append(f"{esc(r['condition'])} & {esc(r['arm'])} & {fmt(r['gross_return'])} & {fmt(r['sharpe'])} & {fmt(r['max_drawdown'])} & {fmt(r['turnover'])} " + r'\\')
 tex += [r'\hline\end{tabular}\caption{Mean linked-path metrics across nine crossed seed pairs. Returns and drawdown are fractions.}\end{table}',r'\begin{figure}[htbp]\centering\includegraphics[width=.85\linewidth]{../figures/intervals.pdf}\caption{Pointwise seven-day paired block-bootstrap intervals.}\end{figure}',r'The registered component changes and state-dependent expert diagnostics are reported separately. Gate weights lie in the simplex over four fixed experts; their ability to change a call is bounded by the expert-probability convex hull. Results do not isolate memory from latent-state representation or additional gate capacity, and do not establish deployment readiness.']
 put(thesis/'phase5a.tex','\n'.join(tex)+'\n');put(thesis/'standalone.tex',r'\documentclass{article}'+'\n'+r'\usepackage{graphicx}'+'\n'+r'\begin{document}'+'\n'+r'\input{phase5a.tex}'+'\n'+r'\end{document}'+'\n')
 for _ in range(2):subprocess.run(['pdflatex','-no-shell-escape','-interaction=nonstopmode','-halt-on-error','standalone.tex'],cwd=thesis,stdin=subprocess.DEVNULL,check=True,stdout=subprocess.DEVNULL,timeout=120)
 log=(thesis/'standalone.log').read_text(errors='replace')
 if 'Overfull \\hbox' in log or 'undefined references' in log.lower() or 'undefined reference' in log.lower():raise ValueError('LaTeX layout or reference failure')
 pdf=(thesis/'standalone.pdf').read_bytes();hmmfit5a._write_once(thesis/'phase5a.pdf',pdf)
 text=subprocess.check_output(['pdftotext','-layout',str(thesis/'phase5a.pdf'),'-'],text=True,timeout=60)
 if 'Causal regime context' not in text or not text.strip():raise ValueError('compiled report text missing')
 import pdf_layout5a
 layout=pdf_layout5a.check(thesis/'phase5a.pdf')
 files={str(p.relative_to(review)):hmmfit5a.sha(p) for p in sorted(review.rglob('*')) if p.is_file() and (p.suffix in ('.md','.json','.pdf','.tex','.npz'))}
 value={'status':'pass','synthetic_only':synthetic,'design_sha256':design,'annual_lock_sha256':lock['sha256'],'analysis_sha256':hmmfit5a.sha(root/'analysis/COMMIT.json'),'diagnostics_sha256':hmmfit5a.sha(root/'review/diagnostics/AGGREGATE.json'),'counts':{'annual':108,'linked':36,'daily':39456,'contrasts':10,'intervals':30},'files':files,'pdf_no_shell_escape':True,'pdf_layout':layout,'limitations':'Retrospective conditional gross analysis; no live outcomes.'}
 hmmfit5a._write_once(root/'REPORT_VERIFIED.json',(json.dumps(value,sort_keys=True,allow_nan=False)+'\n').encode());return value
