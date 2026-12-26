"""Thesis tables, figures and PDF from locked Phase 5B aggregates only."""
import io,json,os,subprocess,tempfile
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import annual_lock5b,fit_stage5b,models5b,receipt5b,store5b

def _read(p):
 p=Path(p).absolute()
 if p.is_symlink() or p.resolve()!=p or not p.is_file():raise ValueError('unsafe/missing report input')
 return json.loads(p.read_text())
def _unit(folder,kind,key,design):
 binding=_read(folder/'binding.json');value=store5b.verify(folder,kind,key,binding)
 if value is None or binding.get('design_sha256')!=design:raise ValueError('unverified report dependency')
 return binding,value
def _put(path,value):store5b.put_once(path,(json.dumps(value,sort_keys=True,allow_nan=False,indent=2)+'\n').encode())
def _fmt(v):return 'undefined' if v is None or not np.isfinite(v) else f'{float(v):.4f}'
def _mean(values):
 a=np.asarray([v for v in values if v is not None],dtype=float);return float(a.mean()) if len(a) else np.nan
def _snapshot(root,design,guard,fixture_lock=None):
 if guard() is not True:raise RuntimeError('report requires resource guard')
 if fixture_lock is None:lock=annual_lock5b.verify(root,design,guard)
 else:
  if receipt5b._scope(root)!='synthetic' or not callable(fixture_lock):raise ValueError('fixture lock forbidden in production')
  lock=fixture_lock(root,design)
 ab,analysis=_unit(root/'analysis/registered','registered_analysis','phase5b',design);db,diag=_unit(root/'diagnostics/aggregate','diagnostics','phase5b',design)
 if ab.get('annual_lock_sha256')!=lock['sha256'] or db.get('annual_lock_sha256')!=lock['sha256'] or analysis.get('status')!='pass_registered_analysis' or diag.get('status')!='pass_diagnostics' or len(analysis['intervals'])!=33 or len(analysis['annual'])!=45 or len(analysis['linked'])!=15 or len(diag['cells'])!=9:raise ValueError('incomplete report prerequisites')
 models=[];alloc=[];cal=[];selection=[];rankings=[]
 for fold in (1,2,3):
  base=root/'models'/f'fold{fold}'
  for j in range(1,7):
   _,v=_unit(base/f'E{j}','expert',f'fold{fold}_E{j}',design);models.append({'fold':fold,**v})
  for width in (4,6):
   _,v=_unit(base/f'K{width}','allocator',f'fold{fold}_K{width}',design);alloc.append({'fold':fold,'policy':f'K{width}',**v})
  _,v=_unit(base/'S','single_selection',f'fold{fold}_S',design);selection.append({'fold':fold,**v})
  for window in ('short','broad'):
   _,v=_unit(root/'rankings'/f'fold{fold}_{window}','ranking',f'fold{fold}_{window}',design);rankings.append(v)
  for p in models5b.POLICIES[:12]:
   _,v=_unit(base/'calibration'/p,'scoring_calibration',f'fold{fold}_{p}',design);cal.append({'fold':fold,**v})
 if len(models)!=18 or len(alloc)!=6 or len(cal)!=36:raise ValueError('report fit inventory')
 scores=[]
 for fold in (1,2,3):
  for seed in (42,43,44):
   for p in models5b.POLICIES:
    key=f'fold{fold}_e{seed}_{p}_p20';binding,v=_unit(root/'scores'/key,'score',key,design)
    if binding.get('annual_lock_sha256')!=lock['sha256']:raise ValueError('scoring lock changed')
    scores.append(v)
 canonical=_read(root/'numeric/CANONICAL_COMMIT.json')
 if canonical.get('design_sha256')!=design or canonical.get('annual_lock_sha256')!=lock['sha256'] or canonical.get('canonical_sha256')!=fit_stage5b.bytes_sha(root/'numeric/canonical.npz'):raise ValueError('report canonical commitment')
 with np.load(root/'numeric/canonical.npz',allow_pickle=False) as z:daily=z['daily'].copy();selected=z['selected'].copy();dates=z['dates'].copy()
 if daily.shape!=(1096,3,14) or selected.shape!=(3,) or not np.array_equal(dates,np.arange('2023-01-01','2026-01-01',dtype='datetime64[D]')):raise ValueError('report canonical axes')
 return lock,analysis,diag,models,alloc,cal,selection,rankings,scores,daily,selected,dates

def run(root,design,guard,*,fixture_lock=None):
 root=Path(root).resolve(strict=True);lock,analysis,diag,models,alloc,cal,selection,rankings,scores,daily,selected,dates=_snapshot(root,design,guard,fixture_lock)
 review=root/'review';tables=review/'tables';fig=review/'figures';thesis=review/'thesis'
 for p in (tables,fig,thesis,review/'figure_sources'):p.mkdir(mode=0o700,parents=True,exist_ok=True)
 datasets={'annual_metrics':analysis['annual'],'linked_metrics':analysis['linked'],'intervals':analysis['intervals'],'sensitivity':analysis['sensitivity'],'expert_fits':models,'allocation_fits':alloc,'selection':selection,'rankings':rankings,'calibration':cal,'predictive_scores':scores,'diagnostics':diag}
 for name,value in datasets.items():_put(tables/(name+'.json'),value)
 store5b.put_once(review/'figure_sources'/'report5b.py',Path(__file__).read_bytes())
 os.environ.setdefault('MPLCONFIGDIR',str(root/'tmp'/'matplotlib'));import matplotlib
 matplotlib.use('Agg');matplotlib.rcParams.update({'font.size':9,'pdf.fonttype':42})
 import matplotlib.pyplot as plt
 from matplotlib.backends.backend_pdf import PdfPages
 def save(name):
  if guard() is not True:raise RuntimeError('lost resource guard')
  out=io.BytesIO();plt.tight_layout();plt.savefig(out,format='pdf',bbox_inches='tight',metadata={'Creator':'Phase 5B','CreationDate':datetime(2020,1,1,tzinfo=timezone.utc),'ModDate':datetime(2020,1,1,tzinfo=timezone.utc)});plt.close();store5b.put_once(fig/(name+'.pdf'),out.getvalue())
 plt.figure(figsize=(9,2));plt.axis('off');plt.text(.01,.7,'Causal price and L1 snapshots → six economic signals → constrained A-fit gains');plt.text(.01,.3,'B-fit fixed allocations → p20 policy → frozen historical execution');save('mechanisms')
 gain=np.array([[next(x['gain'] for x in models if x['fold']==f and x['expert']==j) for j in range(1,7)] for f in (1,2,3)])
 activity=np.array([[next(x['training_active']/x['training_hits'] for x in models if x['fold']==f and x['expert']==j) for j in range(1,7)] for f in (1,2,3)])
 for name,matrix,label in (('expert_gains',gain,'Constrained gain'),('expert_activity',activity,'A-fit active fraction')):
  plt.figure(figsize=(7,2.7));plt.imshow(matrix,aspect='auto',vmin=0);plt.colorbar(label=label);plt.yticks(range(3),['Fold 1','Fold 2','Fold 3']);plt.xticks(range(6),[f'E{j}' for j in range(1,7)]);save(name)
 for field,name in (('action_disagreement','pairwise_action_disagreement'),('both_active_action_disagreement','pairwise_active_disagreement')):
  matrix=np.zeros((6,6))
  for i in range(6):
   for j in range(i+1,6):
    values=[next(r[field] for r in c['pairs']['own_p20_hits']['pairs'] if (r['expert_i'],r['expert_j'])==(i+1,j+1)) for c in diag['cells']];matrix[i,j]=matrix[j,i]=_mean(values)
  plt.figure(figsize=(5,4));plt.imshow(matrix,vmin=0,vmax=1);plt.colorbar(label='Disagreement fraction');plt.xticks(range(6),[f'E{j}' for j in range(1,7)]);plt.yticks(range(6),[f'E{j}' for j in range(1,7)]);save(name)
 plt.figure(figsize=(8,3));v=[c['pairs']['own_p20_hits']['all_neutral']/max(1,c['pairs']['own_p20_hits']['rows']) for c in diag['cells']];plt.bar(range(9),v);plt.xticks(range(9),[f"{c['fold']}/{c['seed']}" for c in diag['cells']],rotation=45);plt.ylabel('All-neutral fraction');plt.xlabel('Fold / seed, p20 observed hits');save('all_neutral')
 plt.figure(figsize=(8,3))
 for j,name in enumerate(('old_B1','old_B3','new_price4','new_six')):
  values=[c['reachability'][name]['reachable']/max(1,c['reachability'][name]['p20']) for c in diag['cells']];plt.plot(range(9),values,marker='o',label=name)
 plt.xticks(range(9),[f"{c['fold']}/{c['seed']}" for c in diag['cells']],rotation=45);plt.ylabel('Reachable action-change fraction');plt.legend(ncol=2);save('reachability')
 plt.figure(figsize=(8,3));x=np.arange(9);left=[c['matched_pairs']['SH01']['assumed_flat_calls']['left_only'] for c in diag['cells']];right=[c['matched_pairs']['SH01']['assumed_flat_calls']['right_only'] for c in diag['cells']];plt.bar(x-.18,left,.36,label='K6 call, S abstains');plt.bar(x+.18,right,.36,label='S call, K6 abstains');plt.xticks(x,[f"{c['fold']}/{c['seed']}" for c in diag['cells']],rotation=45);plt.ylabel('Decision count');plt.legend();save('abstention_movement')
 plt.figure(figsize=(7,3));W=np.array([v['weights']+[0.]*(6-len(v['weights'])) for v in alloc]);plt.imshow(W,aspect='auto',vmin=0,vmax=1);plt.colorbar(label='Fixed weight');plt.yticks(range(6),[f"F{x['fold']} {x['policy']}" for x in alloc]);plt.xticks(range(6),[f'E{j}' for j in range(1,7)]);save('allocation_weights')
 plt.figure(figsize=(8,3));x=np.arange(9)
 for offset,w in ((-.18,'short'),(.18,'broad')):
  values=[c['window_coverage'][w]['new']['observed_hits']['selection_mass_share'] for c in diag['cells']];plt.bar(x+offset,[np.nan if v is None else v for v in values],.36,label=w)
 plt.xticks(x,[f"{c['fold']}/{c['seed']}" for c in diag['cells']],rotation=45);plt.ylabel('Supported posterior mass / p20 hit');plt.legend();save('validation_coverage')
 plt.figure(figsize=(8,2.7));flags=np.array([[int(c['highest_volatility']['state'] in c['window_coverage'][window]['new']['supported_states']) for window in ('short','broad')] for c in diag['cells']]);plt.imshow(flags,aspect='auto',vmin=0,vmax=1);plt.yticks(range(9),[f"{c['fold']}/{c['seed']}" for c in diag['cells']]);plt.xticks((0,1),('short B-validation','broad B'));plt.colorbar(label='Highest-volatility state supported');save('high_volatility_support')
 plt.figure(figsize=(8,3));loss=np.array([[np.nan if c['highest_volatility']['losses_E1_to_E6_F4_F6_neutral'] is None else c['highest_volatility']['losses_E1_to_E6_F4_F6_neutral'][j] for j in range(9)] for c in diag['cells']]);plt.imshow(loss,aspect='auto');plt.colorbar(label='State-weighted log loss');plt.yticks(range(9),[f"{c['fold']}/{c['seed']}" for c in diag['cells']]);plt.xticks(range(9),[f'E{j}' for j in range(1,7)]+['F4','F6','0.5']);save('highest_volatility_losses')
 plt.figure(figsize=(8,3));x=np.arange(9);vals=[c['matched_pairs']['SH01'] for c in diag['cells']];plt.bar(x-.18,[v['left_only'] for v in vals],.36,label='K6-only fills');plt.bar(x+.18,[v['right_only'] for v in vals],.36,label='S-only fills');plt.xticks(x,[f"{c['fold']}/{c['seed']}" for c in diag['cells']],rotation=45);plt.ylabel('Unmatched fills');plt.legend();save('matched_trades')
 alias=np.empty((1096,3))
 for year,band in enumerate((slice(0,365),slice(365,731),slice(731,1096))):alias[band]=daily[band,:,selected[year]]
 plt.figure(figsize=(9,3))
 for name in ('K6','F6','OP','OL','S'):
  d=alias if name=='S' else daily[:,:,models5b.POLICIES.index(name)];wealth=np.cumprod(1+d,axis=0);plt.plot(dates,wealth.mean(axis=1),label=name)
 plt.ylabel('Mean linked wealth across seeds');plt.legend(ncol=5);save('linked_wealth')
 plt.figure(figsize=(9,3))
 for name in ('K6','F6','S'):
  d=alias if name=='S' else daily[:,:,models5b.POLICIES.index(name)];wealth=np.cumprod(1+d,axis=0);peak=np.maximum.accumulate(np.vstack((np.ones((1,3)),wealth)),axis=0)[1:];plt.plot(dates,np.mean(1-wealth/peak,axis=1),label=name)
 plt.ylabel('Daily-mark drawdown (descriptive)');plt.legend();save('daily_drawdown')
 plt.figure(figsize=(8,3));annual=analysis['annual'];
 for name in ('K6','F6','S','OP','OL'):
  vals=[next(r['mean_gross_return'] for r in annual if r['year']==year and r['policy']==name) for year in (2023,2024,2025)];plt.plot((2023,2024,2025),vals,marker='o',label=name)
 plt.xticks((2023,2024,2025));plt.ylabel('Mean annual gross return');plt.legend(ncol=5);save('annual_returns')
 plt.figure(figsize=(8,3));
 for name in ('K6','F6','S','OP','OL'):
  row=next(x for x in analysis['linked'] if x['policy']==name);plt.plot((42,43,44),[np.nan if x['sharpe'] is None else x['sharpe'] for x in row['seeds']],marker='o',label=name)
 plt.xticks((42,43,44));plt.xlabel('Upstream seed');plt.ylabel('Linked Sharpe');plt.legend(ncol=5);save('seed_sensitivity')
 plt.figure(figsize=(5,4));
 for name in ('K6','F6','S'):
  sums=np.zeros((10,3))
  for score in scores:
   # S is a per-fold alias and is represented by its selected standalone head.
   fold=int(score['key'].split('_')[0][4:]);policy=score['key'].split('_')[2]
   wanted=f'E{selection[fold-1]["single_expert"]}' if name=='S' else name
   if policy!=wanted or '_e42_' not in score['key']:continue
   row=next(x for x in score['rows'] if x['subset']=='all' and x['version']=='raw')
   for j,v in enumerate(row['direction']['reliability']):
    if v['count']:sums[j]+=np.array([v['count'],v['count']*v['mean_probability'],v['count']*v['observed_rate']])
  ok=sums[:,0]>0
  if ok.any():plt.plot(sums[ok,1]/sums[ok,0],sums[ok,2]/sums[ok,0],marker='o',label=name)
 plt.plot([0,1],[0,1],color='grey',linestyle='--');plt.xlabel('Mean predicted conditional probability');plt.ylabel('Observed upper fraction');plt.legend();save('conditional_calibration')
 plt.figure(figsize=(8,4));ivs=[r for r in analysis['intervals'] if r['block_days']==7 and r['contrast']!='LL01'];
 for j,row in enumerate(ivs):
  if row['estimate'] is not None:
   plt.plot(row['estimate'],j,'o',color='black')
   if row['lower'] is not None and row['upper'] is not None:plt.plot([row['lower'],row['upper']],[j,j],color='tab:blue')
 plt.axvline(0,color='grey',linewidth=.8);plt.yticks(range(len(ivs)),[r['contrast']+(' (primary)' if r['contrast']=='SH01' else '') for r in ivs]);plt.xlabel('Paired Sharpe difference; pointwise 95% interval');save('sharpe_intervals')
 primary=next(x for x in analysis['intervals'] if (x['contrast'],x['block_days'])==('SH01',7));ll=next(x for x in analysis['intervals'] if (x['contrast'],x['block_days'])==('LL01',7));lines=['# Phase 5B: expert complementarity','',f"Primary K6 minus preselected S linked Sharpe: {_fmt(primary['estimate'])}; seven-day 95% interval [{_fmt(primary['lower'])}, {_fmt(primary['upper'])}], {primary['valid']}/5000 finite draws.",f"Supplementary raw conditional log-loss K6 minus S: {_fmt(ll['estimate'])}; interval [{_fmt(ll['lower'])}, {_fmt(ll['upper'])}].",'', 'All values are retrospective, gross and zero-cost; undefined Sharpe values remain undefined. See the registered tables for all seeds, years, comparisons, support and diagnostics.', '', '| Policy | Gross return | Sharpe | Maximum drawdown | Turnover |','|---|---:|---:|---:|---:|']
 for row in analysis['linked']:
  m=row['mean'];lines.append(f"| {row['policy']} | {_fmt(m['gross_return'])} | {_fmt(m['sharpe'])} | {_fmt(m['max_drawdown'])} | {_fmt(m['turnover'])} |")
 lines += ['', '## Registered comparisons','', '| Contrast | Estimate | Lower 95% | Upper 95% | Finite draws |','|---|---:|---:|---:|---:|']
 for row in analysis['intervals']:
  if row['block_days']==7:lines.append(f"| {row['contrast']} | {_fmt(row['estimate'])} | {_fmt(row['lower'])} | {_fmt(row['upper'])} | {row['valid']}/5000 |")
 lines += ['', '## Frozen experts and selection','', '| Fold | Expert | Scale | Gain | A-fit active | A-validation active loss |','|---:|---|---:|---:|---:|---:|']
 for row in models:lines.append(f"| {row['fold']} | E{row['expert']} | {_fmt(row['scale'])} | {_fmt(row['gain'])} | {row['training_active']} | {_fmt(row['validation_loss_active'])} |")
 for row in selection:lines.append(f"\nFold {row['fold']} preselected E{row['single_expert']} on B-fit. ")
 for row in alloc:lines.append(f"\nFold {row['fold']} {row['policy']} weights: "+', '.join(_fmt(v) for v in row['weights'])+'.')
 controls=diag['positive_controls'];lines += ['', '## Support and trading diagnostics','',f"Across the matched historical clocks the high-volatility state's posterior mass share among screened observed hits was {_fmt(controls['highest_volatility_hit_mass_share'])}; short-window legacy support covered {_fmt(controls['short_supported_hit_mass_share'])}. These are fractional posterior masses, not independent event counts.", 'The tables preserve state-by-state support, all 15 expert pairs, neutral-adjusted ablations, matching categories, exit reasons and timeouts. Reachability is an assumed-flat upper bound and does not establish predictive skill.', '', '## Method and limitations','', 'Six fixed, interpretable signals were fitted only on chronological A-fit hits. Constant allocations and the single-expert selection used B-fit hits; C calibration was scoring-only. Trading used raw probabilities, the frozen p20 screen, midpoint fills and no costs. The three seeds share the same historical dates and are not independent histories. Confidence intervals are pointwise and conditional on the fitted models. Sparse states, neutral experts, flat accounts and unavailable exit-time posteriors are retained. Results do not establish live or after-cost profitability.', '', 'The complete registered diagnostic, fit, score and interval tables are in `tables/`; the figures are in `figures/`.']
 store5b.put_once(review/'REPORT.md',('\n'.join(lines)+'\n').encode())
 tex=[r'\section{Economically differentiated directional experts}',r'The six experts represent trend continuation, mean reversion, momentum exhaustion, volatility breakout, book pressure and liquidity recovery. Each constrained gain is fitted chronologically; inactive signals retain probability $0.5$. Fixed mixtures, learned constant allocations, an active-only mixture, two inherited controls and an advance selected expert are evaluated under the original $p20$ trading screen and zero costs.',r'\begin{table}[htbp]\centering\small\begin{tabular}{lrrrr}\hline',r'Policy & Gross return & Sharpe & Max. drawdown & Turnover \\ \hline']
 for row in analysis['linked']:
  m=row['mean'];tex.append(f"{row['policy']} & {_fmt(m['gross_return'])} & {_fmt(m['sharpe'])} & {_fmt(m['max_drawdown'])} & {_fmt(m['turnover'])} " + chr(92)*2)
 tex += [r'\hline\end{tabular}\caption{Equally weighted means of the three linked seed paths. Undefined Sharpe values are not replaced by zero.}\end{table}',f"The primary paired K6 minus S Sharpe contrast is {_fmt(primary['estimate'])}, with seven-day 95\\% interval [{_fmt(primary['lower'])}, {_fmt(primary['upper'])}] based on {primary['valid']} finite draws out of 5000. The supplementary K6 minus S raw conditional log-loss contrast is {_fmt(ll['estimate'])}.",r'\begin{figure}[htbp]\centering\includegraphics[width=.9\linewidth]{../figures/sharpe_intervals.pdf}\caption{Registered paired Sharpe contrasts with pointwise seven-day intervals.}\end{figure}',r'The experiment is retrospective and conditional on fitted models and shared historical dates. Its gross midpoint results do not include fees, funding or slippage. Unsupported regimes, undefined ratios and neutral predictions are retained.']
 store5b.put_once(thesis/'phase5b.tex',('\n'.join(tex)+'\n').encode());wrapper=r'''\documentclass{article}
\usepackage[margin=1in]{geometry}
\usepackage{graphicx}
\pdfinfoomitdate=1
\pdftrailerid{}
\begin{document}
\input{phase5b.tex}
\end{document}
''';store5b.put_once(thesis/'main.tex',wrapper.encode())
 with tempfile.TemporaryDirectory(prefix='phase5b-tex-',dir=root/'tmp') as tmp:
  env=dict(os.environ,SOURCE_DATE_EPOCH='1577836800',FORCE_SOURCE_DATE='1');cmd=['pdflatex','-no-shell-escape','-interaction=nonstopmode','-halt-on-error','-output-directory',tmp,'main.tex'];p=subprocess.run(cmd,cwd=thesis,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=180)
  if p.returncode:raise RuntimeError('LaTeX compilation failed: '+p.stdout[-5000:])
  if 'Overfull \\hbox' in p.stdout:raise ValueError('LaTeX output has an overfull horizontal box')
  store5b.put_once(thesis/'phase5b.pdf',(Path(tmp)/'main.pdf').read_bytes())
  inspect=subprocess.run(['pdfinfo',str(thesis/'phase5b.pdf')],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=30)
  if inspect.returncode or 'Pages:' not in inspect.stdout:raise ValueError('compiled PDF inspection failed')
  text=subprocess.run(['pdftotext',str(thesis/'phase5b.pdf'),'-'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=30)
  if text.returncode or 'Economically differentiated' not in text.stdout or 'K6' not in text.stdout:raise ValueError('compiled PDF text verification failed')
 files=sorted(p.relative_to(root).as_posix() for p in review.rglob('*') if p.is_file() and p!=review/'REPORT_MANIFEST.json');value={'status':'pass_report','design_sha256':design,'annual_lock_sha256':lock['sha256'],'files':files,'sha256':{p:fit_stage5b.bytes_sha(root/p) for p in files}}
 store5b.put_once(review/'REPORT_MANIFEST.json',store5b.encode(value));return value

def verify(root,design,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('report verification requires resource guard')
 lock=annual_lock5b.verify(root,design,guard);m=_read(root/'review/REPORT_MANIFEST.json');files=m.get('files')
 if m.get('status')!='pass_report' or m.get('design_sha256')!=design or m.get('annual_lock_sha256')!=lock['sha256'] or not isinstance(files,list) or files!=sorted(set(files)) or set(files)!=set(m.get('sha256',{})):raise ValueError('report manifest identity')
 required={'review/REPORT.md','review/thesis/phase5b.tex','review/thesis/main.tex','review/thesis/phase5b.pdf','review/tables/annual_metrics.json','review/tables/linked_metrics.json','review/tables/intervals.json','review/tables/diagnostics.json','review/figure_sources/report5b.py'}
 if not required.issubset(files):raise ValueError('incomplete report inventory')
 for name in files:
  if not name.startswith('review/') or '..' in Path(name).parts or fit_stage5b.bytes_sha(root/name)!=m['sha256'][name]:raise ValueError('report artifact changed '+name)
 if m['sha256']['review/figure_sources/report5b.py']!=fit_stage5b.bytes_sha(Path(__file__)):raise ValueError('figure source identity')
 a=_read(root/'analysis/registered/payload.json');
 for file,field in (('annual_metrics','annual'),('linked_metrics','linked'),('intervals','intervals'),('sensitivity','sensitivity')):
  if _read(root/'review/tables'/f'{file}.json')!=a[field]:raise ValueError('report table source mismatch '+file)
 if len(a['annual'])!=45 or len(a['linked'])!=15 or len(a['intervals'])!=33:raise ValueError('report inventory mismatch')
 pdf=root/'review/thesis/phase5b.pdf';info=subprocess.run(['pdfinfo',str(pdf)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=30);text=subprocess.run(['pdftotext',str(pdf),'-'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=30)
 if info.returncode or text.returncode or 'Pages:' not in info.stdout or 'Economically differentiated' not in text.stdout:raise ValueError('report PDF verification')
 return m
