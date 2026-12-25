"""Thesis/report generation from verified Phase 4B annual records.

report(root, records, diagnostics, guard_check=..., synthetic_only=False)
requires exactly 108 linked4b.Annual records, authenticated by the caller.
Diagnostics is a mapping with verified aggregate-only lists:
  matching_totals: rows with left_entries,right_entries,common_same,opposite,
                   left_only,right_only (nonnegative integers)
  gate_stability: rows e,g,condition,arm,mean_max_weight,best_epoch
  reliability: rows condition,arm,mean_probability,observed_rate,count
  trade_summary: list of aggregate trading diagnostic rows
  expert_diversity: list of aggregate expert diagnostic rows
Each list must be nonempty; no result is invented to fill missing diagnostics.
Production always calls linked4b.analyze and enforces the registered 4A control.
The synthetic path is allowed only in an explicitly isolated temporary fixture.
"""
import hashlib,json,os,subprocess,tempfile,time
from datetime import datetime
from pathlib import Path
import numpy as np
import linked4b,paired4b,descriptive4b

SEEDS=(42,43,44);CONDS=('X1','X2');ARMS=('A','N')

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def clean(x):
 if isinstance(x,np.ndarray):return clean(x.tolist())
 if isinstance(x,np.generic):return clean(x.item())
 if isinstance(x,float):return x if np.isfinite(x) else None
 if isinstance(x,dict):return {str(k):clean(v) for k,v in x.items()}
 if isinstance(x,(list,tuple)):return [clean(v) for v in x]
 if x is None or isinstance(x,(bool,int,str)):return x
 raise TypeError('unsupported result type '+str(type(x)))
def write(path,obj):
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(json.dumps(clean(obj),sort_keys=True,indent=2,allow_nan=False)+'\n')
def val(x,digits=4):return '--' if x is None or not np.isfinite(x) else f'{x:.{digits}f}'
def check(ok,msg):
 if not ok:raise ValueError(msg)

def report(root, records, diagnostics, *, guard_check, synthetic_only=False):
 root=Path(root).resolve()
 check(callable(guard_check) and guard_check() is True,'guard required')
 check(type(synthetic_only) is bool,'synthetic flag')
 if synthetic_only:
  run_tmp=Path(__file__).resolve().parents[2]/'tmp'
  marker=root/'SYNTHETIC_ONLY'
  check((root.is_relative_to(run_tmp) or root.is_relative_to(Path(tempfile.gettempdir()).resolve())) and marker.is_file() and not marker.is_symlink() and marker.read_text()=='phase4b-synthetic-fixture-v1\n','synthetic output must be isolated under an approved temporary root')
 design=root/'DESIGN_FROZEN.json';check(design.is_file() and not design.is_symlink(),'design freeze missing')
 if not synthetic_only:
  import annual_lock4b
  lock=annual_lock4b.verify(root,sha(design));diag_path=root/'review/diagnostics/AGGREGATE.json'
  check(diag_path.is_file() and not diag_path.is_symlink() and json.loads(diag_path.read_text())==diagnostics and diagnostics.get('annual_lock_sha256')==lock['sha256'] and diagnostics.get('design_sha256')==sha(design),'diagnostic/annual lock identity')
 check(isinstance(diagnostics,dict),'diagnostics mapping')
 for name in ('matching_totals','gate_stability','reliability','trade_summary','expert_diversity'):
  check(isinstance(diagnostics.get(name),list) and diagnostics[name], 'missing diagnostics '+name)
 if not synthetic_only:
  for name in ('fit_diagnostics','prediction_summary','feature_support','fixed_benchmark','breakout_masks','expert_prediction'):
   check(isinstance(diagnostics.get(name),list) and diagnostics[name], 'missing diagnostics '+name)
 for r in diagnostics['matching_totals']:
  c,o,l,v=(r[k] for k in ('common_same','opposite','left_only','right_only'))
  check(all(type(n) is int and n>=0 for n in (c,o,l,v,r['left_entries'],r['right_entries'])) and r['left_entries']==c+o+l and r['right_entries']==c+o+v,'matching conservation')
 result=linked4b.summarize(records) if synthetic_only else linked4b.analyze(records)
 daily,ext,metrics,matrices,intervals=result
 if not synthetic_only:
  a=root/'analysis';commit=json.loads((a/'COMMIT.json').read_text())
  check(commit=={'status':'pass','design_sha256':sha(design),'annual_lock_sha256':lock['sha256'],'results_sha256':sha(a/'RESULTS.npz'),'intervals_sha256':sha(a/'intervals.json'),'matrices_sha256':sha(a/'matrices.json'),'counts':{'annual':108,'linked':36,'daily':39456,'contrasts':20,'intervals':60}},'analysis commitment')
  with np.load(a/'RESULTS.npz',allow_pickle=False) as z:
   check(set(z.files)=={'daily','extrema','dates'} and np.array_equal(z['daily'],daily) and np.array_equal(z['extrema'],ext) and np.array_equal(z['dates'],linked4b.DATES),'analysis numerical mismatch')
  check(json.loads((a/'intervals.json').read_text())==clean(intervals) and json.loads((a/'matrices.json').read_text())==clean(matrices),'analysis statistical mismatch')
 desc=descriptive4b.describe(daily)
 out=root/'review';tables=out/'tables';fig=out/'figures';thesis=out/'thesis'
 for p in (tables,fig,thesis,out/'numeric'):p.mkdir(parents=True,exist_ok=True)
 np.savez_compressed(out/'numeric/canonical.npz',daily=daily,extrema=ext,dates=linked4b.DATES)
 rows=[]
 for i,e in enumerate(SEEDS):
  for j,g in enumerate(SEEDS):
   for x,c in enumerate(CONDS):
    for a,arm in enumerate(ARMS):
     rows.append(dict(e=e,g=g,condition=c,arm=arm,**{name:clean(v[i,j,x,a]) for name,v in metrics.items()}))
 write(tables/'linked_metrics.json',rows);write(tables/'intervals.json',intervals)
 write(tables/'matrices.json',matrices);write(tables/'descriptive.json',desc)
 for name in ('matching_totals','gate_stability','reliability','trade_summary','expert_diversity'):write(tables/(name+'.json'),diagnostics[name])
 for name in ('fit_diagnostics','prediction_summary','feature_support','fixed_benchmark','breakout_masks','expert_prediction'):
  if name in diagnostics:write(tables/(name+'.json'),diagnostics[name])
 annual=[]
 for rec in records:
  y=rec.daily;k=rec.key
  annual.append({'fold':k.fold,'year':k.year,'e':k.e,'g':k.g,'condition':k.condition,'arm':k.arm,'gross_return':float(np.prod(1+y)-1),'sharpe':clean(paired4b.sharpe(y,0)),'max_drawdown':float(rec.extrema[3]),'turnover':float(rec.extrema[4]),'origin':rec.origin})
 write(tables/'annual_metrics.json',annual)
 def mean_or_none(values):
  vals=np.asarray([np.nan if x is None else x for x in values],dtype=float)
  return None if not np.isfinite(vals).all() else float(vals.mean())
 aggregates=[]
 for c in CONDS:
  for arm in ARMS:
   for group in ('diagonal','off_diagonal','all'):
    selected=[r for r in rows if r['condition']==c and r['arm']==arm and (group=='all' or (r['e']==r['g'])==(group=='diagonal'))]
    aggregates.append({'condition':c,'arm':arm,'group':group,'paths':len(selected),**{metric:mean_or_none([r[metric] for r in selected]) for metric in ('gross_return','sharpe','max_drawdown','turnover')}})
 write(tables/'aggregate_metrics.json',aggregates)
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 shared=np.concatenate([np.abs(np.asarray(matrices[n])[np.isfinite(np.asarray(matrices[n]))]) for n in ('T','N_change','A_change')]);shared_lim=float(shared.max()) if shared.size and shared.max()>0 else 1.
 for name in ('T','N_change','A_change','D1','D2'):
  v=np.asarray(matrices[name]);finite=np.abs(v[np.isfinite(v)]);lim=shared_lim if name in ('T','N_change','A_change') else (float(finite.max()) if finite.size and finite.max()>0 else 1.)
  f,ax=plt.subplots(figsize=(4.8,4));im=ax.imshow(v,vmin=-lim,vmax=lim,cmap='coolwarm');f.colorbar(im,ax=ax,label='Sharpe difference')
  ax.set(xticks=range(3),yticks=range(3),xticklabels=SEEDS,yticklabels=SEEDS,xlabel='Gate seed',ylabel='Upstream seed',title=name.replace('_',' '))
  for i in range(3):
   for j in range(3):
    ax.text(j,i,val(v[i,j],3),ha='center',va='center',fontsize=9,bbox=dict(facecolor='white',alpha=.7,edgecolor='black' if i==j else 'none'))
  f.tight_layout();f.savefig(fig/(name+'.pdf'));plt.close(f)
 primary=[r for r in intervals if r['block_days']==7 and r['contrast'] in ('T_off','T_diag','T_all','N_change_off','A_change_off','D1_off','D2_off')]
 f,ax=plt.subplots(figsize=(7,4));labels=[]
 for i,r in enumerate(primary):
  labels.append(r['contrast']);p=r['estimate'];lo=r['lower'];hi=r['upper']
  if p is not None and lo is not None and hi is not None:ax.plot([lo,hi],[i,i],color='black');ax.plot(p,i,'o',color='navy')
 ax.axvline(0,color='gray',linewidth=.8);ax.set(yticks=range(len(labels)),yticklabels=labels,xlabel='Sharpe contrast (95% interval)',title='Seven-day paired blocks');f.tight_layout();f.savefig(fig/'intervals.pdf');plt.close(f)
 f,ax=plt.subplots(figsize=(7,3.8))
 for y in ('2023','2024','2025'):
  v=np.asarray(desc['year'][y]['T']);ax.plot(range(9),v.ravel(),marker='o',label=y)
 ax.set(xticks=range(9),xticklabels=[f'{e}/{g}' for e in SEEDS for g in SEEDS],xlabel='Upstream/gate seed',ylabel='Interaction',title='Annual interaction');ax.legend();f.tight_layout();f.savefig(fig/'year_stability.pdf');plt.close(f)
 f,ax=plt.subplots(1,2,figsize=(8,3.5));gs=diagnostics['gate_stability'];ax[0].hist([v['mean_max_weight'] for v in gs if v['mean_max_weight'] is not None],bins=10);ax[0].set(xlabel='Mean largest gate weight',ylabel='Records');ax[1].hist([v['best_epoch'] for v in gs],bins=15);ax[1].set(xlabel='Selected epoch',ylabel='Records');f.tight_layout();f.savefig(fig/'gate_stability.pdf');plt.close(f)
 f,ax=plt.subplots(figsize=(4,4));rel=diagnostics['reliability'];ax.scatter([v['mean_probability'] for v in rel],[v['observed_rate'] for v in rel],s=[max(5,min(100,v['count']/100)) for v in rel],alpha=.6);ax.plot([0,1],[0,1],color='gray');ax.set(xlim=(0,1),ylim=(0,1),xlabel='Mean forecast',ylabel='Observed fraction',title='Directional reliability');f.tight_layout();f.savefig(fig/'reliability.pdf');plt.close(f)
 f,ax=plt.subplots(2,1,figsize=(8,5),sharex=True)
 for c in range(2):
  for a in range(2):
   w=np.mean(np.cumprod(1+daily[:,:,:,c,a],axis=0),axis=(1,2));ax[0].plot(w,label=f'{CONDS[c]} {ARMS[a]}');ax[1].plot(1-w/np.maximum.accumulate(w))
 ax[0].set(ylabel='Mean gross wealth');ax[1].set(ylabel='Drawdown',xlabel='Day');ax[0].legend();f.tight_layout();f.savefig(fig/'wealth_drawdown.pdf');plt.close(f)
 seven=next(r for r in intervals if (r['contrast'],r['block_days'])==('T_off',7));estimate=seven['estimate'];lo=seven['lower'];hi=seven['upper']
 conclusion='undefined' if estimate is None else ('positive, with interval above zero' if lo is not None and lo>0 else 'negative, with interval below zero' if hi is not None and hi<0 else 'inconclusive at the reported pointwise interval')
 md=['# Phase 4B crossed-seed robustness','',f'Off-diagonal primary interaction: {val(estimate)}; 95% seven-day interval [{val(lo)}, {val(hi)}]. Interpretation: {conclusion}.','', 'This retrospective diagnostic reuses historical dates and previously fitted upstream models. Date intervals condition on fixed fits and are pointwise; they do not establish independent confirmation or deployment readiness. Upstream row effects include the original breakout stream. Gate-seed effects include minibatch order and neural initialization.','', 'Gross returns assume zero transaction costs, no funding, and midpoint execution. Idle dates are retained and annual paths are linked before Sharpe is computed.','', 'The four annual configurations, 3×3 matrices, component effects, confidence intervals, account counts, trade matching, predictive and gate diagnostics are recorded in the accompanying machine-readable tables.']
 md.extend(['','## Methods and chronology','','The directional experts and their A-fit scalers are inherited and frozen. B runs from August 1 to November 1 of the prior year; its first 85% by elapsed time trains each gate and its last 15% validates checkpoint selection. C runs from November 1 to January 1 and fits only a positive, zero-intercept scoring slope; adjusted probabilities never enter trading. E is the following full UTC calendar year. Each supervised slice uses the 600,200 ms purge, observed first-hit labels and the original common eligible minute clock.','', 'Each bank uses 17 standardized expert inputs. X1 gating uses 13 inputs; X2 adds eight Level-1 features for 21 inputs. Affine and neural softmax gates combine the same four expert probabilities. The upstream seed selects both the frozen bank and its matching calibrated breakout stream; the gate seed determines initialization and minibatch order. Gate training uses float64 Adam, batch 512, learning rate 0.001, a 300-epoch cap and selection by validation loss with 20 non-improving epochs. The p20 screen, directional thresholds, delayed midpoint fills, barriers and timeout use the frozen historical rules.','', ('Synthetic fixtures use abbreviated generated support; see the fixture feature-support table.' if synthetic_only else 'The registered B-fit, B-validation and C hit counts by fold are respectively (8467, 567, 4893), (2213, 1286, 2321) and (8729, 504, 7237). Full feature definitions, coverage and independently audited support appear in the feature-support table.')])
 md.extend(['','## Linked trading metrics','','Mean across paths within each named group; return and drawdown are decimal fractions. The nine crossed paths share market dates.','', '| Condition | Gate | Group | Paths | Gross return | Sharpe | Max drawdown | Turnover |','|---|---|---|---:|---:|---:|---:|---:|'])
 for r in aggregates:
  md.append(f"| {r['condition']} | {r['arm']} | {r['group']} | {r['paths']} | {val(r['gross_return'])} | {val(r['sharpe'])} | {val(r['max_drawdown'])} | {val(r['turnover'],1)} |")
 md.extend(['','## Paired uncertainty','','Intervals use 5,000 common-date block draws per block length, resampled within year, with fitted paths fixed. Undefined draws are reported and intervals are conditional on finite draws if any are undefined.','', '| Block days | Off-diagonal estimate | Lower | Upper | Valid | Undefined |','|---:|---:|---:|---:|---:|---:|'])
 for L in (7,3,14):
  q=next(r for r in intervals if (r['contrast'],r['block_days'])==('T_off',L))
  md.append(f"| {L} | {val(q['estimate'])} | {val(q['lower'])} | {val(q['upper'])} | {q['valid']} | {q['undefined']} |")
 md.extend(['','Seven-day component contrasts:','','| Contrast | Estimate | Lower | Upper | Valid | Undefined |','|---|---:|---:|---:|---:|---:|'])
 for name in ('T_diag','T_all','N_change_off','A_change_off','D1_off','D2_off','row42_excess','column42_excess','pair42_interaction'):
  q=next(r for r in intervals if (r['contrast'],r['block_days'])==(name,7))
  md.append(f"| {name} | {val(q['estimate'])} | {val(q['lower'])} | {val(q['upper'])} | {q['valid']} | {q['undefined']} |")
 for name in ('T','N_change','A_change','D1','D2'):
  md.extend(['',f'## {name} matrix','','Rows are upstream seeds 42, 43, 44; columns are gate seeds 42, 43, 44.','','| Upstream | 42 | 43 | 44 |','|---:|---:|---:|---:|'])
  for seed,row in zip(SEEDS,matrices[name]):md.append('| '+str(seed)+' | '+' | '.join(val(v) for v in row)+' |')
 off=desc['off_diagonal'];md.extend(['','## Stability and diagnostics','',f"The six off-diagonal interactions have {off['positive']} positive, {off['zero']} zero, {off['negative']} negative and {off['undefined']} undefined values; median {val(off['median'])}, range [{val(off['minimum'])}, {val(off['maximum'])}]. Year-by-year, omit-one-year, row, column and seed-exclusion matrices are in `tables/descriptive.json`."])
 mask=~np.eye(3,dtype=bool)
 for year in ('2023','2024','2025'):
  m=np.asarray(desc['year'][year]['T']);md.append(f"- {year} mean off-diagonal interaction: {val(np.mean(m[mask]))}.")
 for group,data in off['groups'].items():md.append(f"- {group}: mean {val(data['mean'])} across {data['count']} pairings.")
 match=diagnostics['matching_totals'];md.append(f"Across {len(match)} within-cell comparisons, matched same-side entries total {sum(r['common_same'] for r in match)}, simultaneous opposite entries {sum(r['opposite'] for r in match)}, and unique entries {sum(r['left_only'] for r in match)} left / {sum(r['right_only'] for r in match)} right. These overlapping contrasts are descriptive, not an additive Sharpe decomposition.")
 finite_weights=[r['mean_max_weight'] for r in gs if r['mean_max_weight'] is not None];md.append(f"Gate diagnostics contain {len(gs)} screened/all-minute records; the unweighted mean of defined largest-weight summaries is {val(np.mean(finite_weights) if finite_weights else None)}. Selection histories, saturation, predictive reliability, breakout-mask disagreements and trade exit/timeout statistics are in the accompanying tables.")
 if 'fixed_benchmark' in diagnostics:
  bench=diagnostics['fixed_benchmark'];md.append('The inherited X1 fixed-weight p20 benchmark is contextual only: '+str(len(bench))+' linked upstream paths, each counted once; its mean linked Sharpe is '+val(mean_or_none([r['sharpe'] for r in bench]))+'.')
 recommendation=('The positive pointwise interval supports considering a hierarchy as further exploratory research, not a deployment decision or independent confirmation.' if lo is not None and lo>0 else 'The present interval does not establish a positive interaction; a hierarchy should be treated as an open research question rather than a confirmed improvement.')
 md.extend(['','## Research interpretation','',recommendation+' No later experiment is authorized by this report.'])
 if synthetic_only:md.insert(0,'SYNTHETIC FIXTURE ONLY — no historical inference or research finding.\n')
 (out/'REPORT.md').write_text('\n'.join(md)+'\n')
 tex=[r'\section{Crossed upstream and gate seeds}',r'This retrospective diagnostic crosses three frozen upstream seeds with three gate-training seeds on the original 2023--2025 historical paths. The upstream seed includes its original breakout stream; gate training changes minibatch order and neural initialization. All trading uses the p20 screen and gross midpoint execution.',r'The primary interaction is $T=(N_{X2}-A_{X2})-(N_{X1}-A_{X1})$, averaged across the six off-diagonal seed pairs.',f'The estimate is {val(estimate)} with seven-day paired interval [{val(lo)}, {val(hi)}]; the outcome is {conclusion}. The interval is conditional on the fitted paths and is not independent confirmation.',r'\begin{longtable}{lllrrrr}',r'\toprule Condition & Gate & Group & Return & Sharpe & Max DD & Turnover \\',r'\midrule\endhead']
 if synthetic_only:tex.insert(0,r'\textbf{SYNTHETIC FIXTURE ONLY: no research finding.}')
 for r in aggregates:
  tex.append(f"{r['condition']} & {r['arm']} & {r['group'].replace('_',' ')} & {val(r['gross_return'])} & {val(r['sharpe'])} & {val(r['max_drawdown'])} & {val(r['turnover'],1)} " + chr(92)*2)
 tex.extend([r'\bottomrule\end{longtable}',r'The expert bank has 17 standardized inputs. The affine and nonlinear gates use 13 inputs in X1 and 21 in X2. The B block fits and validates each gate chronologically; C fits a positive zero-intercept scoring slope; only the raw conditional probability is traded. Frozen breakout forecasts follow the upstream seed and remain unchanged across gate seeds.',(r'This synthetic fixture uses abbreviated generated support.' if synthetic_only else r'B fit, B validation and C contain respectively 8,467/567/4,893, 2,213/1,286/2,321, and 8,729/504/7,237 observed directional hits in the three folds. Each slice uses the 600,200 ms purge. Gate optimization uses Adam, 512-observation batches, a maximum of 300 epochs and validation-based early stopping.'),r'Daily-return intervals resample paired dates in non-wrapping blocks within calendar years. Diagnostic and secondary contrasts are exploratory; no seed is treated as an independent market history.',r'\begin{table}[ht]\centering\begin{tabular}{rrrrrr}',r'\toprule Days & Estimate & Lower & Upper & Valid & Undefined \\',r'\midrule'])
 for L in (7,3,14):
  q=next(r for r in intervals if (r['contrast'],r['block_days'])==('T_off',L))
  tex.append(f"{L} & {val(q['estimate'])} & {val(q['lower'])} & {val(q['upper'])} & {q['valid']} & {q['undefined']} " + chr(92)*2)
 tex.extend([r'\bottomrule\end{tabular}\caption{Primary off-diagonal interaction and paired intervals.}\end{table}',r'\begin{longtable}{llrrr}',r'\toprule Matrix & Upstream & Gate 42 & Gate 43 & Gate 44 \\',r'\midrule\endhead'])
 for name in ('T','N_change','A_change','D1','D2'):
  label=name.replace('_',' ')
  for seed,row in zip(SEEDS,matrices[name]):
   tex.append(label+' & '+str(seed)+' & '+' & '.join(val(v) for v in row)+' '+chr(92)*2)
 tex.extend([r'\bottomrule\end{longtable}',f"The six off-diagonal estimates have {off['positive']} positive, {off['zero']} zero, {off['negative']} negative and {off['undefined']} undefined values. {recommendation}",r'The inherited fixed-weight p20 benchmark is contextual and counted once per upstream seed, not once per gate seed. Full annual, subgroup, fitted-gate, predictive, matching and timeout diagnostics accompany the tables.'])
 for name in ('T','N_change','A_change','D1','D2','intervals','year_stability','gate_stability','reliability','wealth_drawdown'):
  caption=name.replace('_',' ');tex.append(r'\begin{figure}[p]\centering\includegraphics[width=.90\linewidth,height=.75\textheight,keepaspectratio]{../figures/'+name+r'.pdf}\caption{'+caption+r'.}\end{figure}')
 (thesis/'phase4b.tex').write_text('\n'.join(tex)+'\n')
 (thesis/'standalone.tex').write_text('\\documentclass{article}\n\\usepackage[margin=1in]{geometry}\n\\usepackage{booktabs,longtable,graphicx}\n\\begin{document}\n\\input{phase4b.tex}\n\\end{document}\n')
 # Compact review documentation is generated from pinned metadata, never from
 # live observations or heartbeat contents.
 if synthetic_only:
  dictionary='Synthetic fixture only: four 17-column expert inputs, 13-column X1 and 21-column X2 gate contexts. No historical feature observations are included.'
  operation={'scope':'synthetic-only fixture','status':'guarded fixture','live_records_read':False}
  provenance={'scope':'synthetic-only fixture','design_sha256':sha(design),'limitations':'Generated inputs and outputs are not research results.'}
 else:
  parent=root.parent/'gate_hierarchical_moe_phase4a_20261224T143203Z';parent_design=parent/'DESIGN_FROZEN.json'
  check(parent_design.is_file() and not parent_design.is_symlink() and sha(parent_design)=='4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37','feature dictionary source identity')
  dictionary=json.loads(parent_design.read_text())['feature_dictionary']
  operational=root/'operational.json';check(operational.is_file() and not operational.is_symlink(),'guard metadata missing')
  op=json.loads(operational.read_text());age=time.time()-datetime.fromisoformat(op['utc']).timestamp();sample=op['sample']
  check(0<=age<=30 and op.get('state')=='running' and not sample.get('alerts') and sample.get('monitor_count')==1,'stale or unhealthy report-time guard')
  operation={'scope':'guard metadata at report generation; final guard evidence is recorded separately','state':op['state'],'sample_age_seconds':age,'resource_guard_alerts':sample['alerts'],'live_service_state':sample['service_state'],'live_process_count':sample['monitor_count'],'heartbeat_age_seconds':sample['panel_age_s'],'pause_count':op['pauses'],'live_records_read':False}
  provenance={'scope':'authenticated frozen predecessor and Phase 4B inputs','phase4b_protocol_sha256':sha(root/'PROTOCOL.md'),'phase4b_design_sha256':sha(design),'phase4a_design_sha256':sha(parent_design),'annual_lock_sha256':lock['sha256'],'analysis_commit_sha256':sha(root/'analysis/COMMIT.json'),'diagnostics_sha256':sha(diag_path),'limits':'Private observations, expert and gate weights, account records and live data are excluded.'}
 (out/'FEATURE_DICTIONARY.md').write_text('# Frozen feature dictionary\n\n'+dictionary+'\n',encoding='utf8')
 write(out/'PROVENANCE.json',provenance);write(out/'OPERATIONAL_SUMMARY.json',operation)
 (out/'REPRODUCE.md').write_text('''# Independent compact-review reproduction

Extract this private ZIP into an empty directory on a machine with Python, NumPy, a LaTeX installation and bubblewrap. The verifier reconstructs linked economics and all paired intervals from the archived daily cube and sufficient annual extrema; it checks the archived matching totals and rebuilds the LaTeX. It does not reconstruct private prices, labels, model fits, orders or executions.

The following Linux pattern mirrors the run's network-isolated verifier. Set `PROJECT` to the project root and `VENV` to its verified Python environment; `REVIEW` is this extracted directory. The project is hidden inside the sandbox. Never mount the live experiment as input.

```bash
REVIEW="$(pwd)"
PROJECT="$HOME/TradingUni"
VENV="$PROJECT/experiments/macrohft_benchmark/.venv311"
PARENT_NS="$(readlink /proc/self/ns/net)"
mkdir -p "$REVIEW/_venv" "$REVIEW/_home" "$REVIEW/_tmp"
bwrap --ro-bind / / --bind "$REVIEW" /tmp --ro-bind "$VENV" /tmp/_venv \\
  --tmpfs "$PROJECT" --unshare-net --chdir /tmp --setenv HOME /tmp/_home \\
  --setenv TMPDIR /tmp/_tmp --setenv OPENBLAS_NUM_THREADS 1 \\
  --setenv OMP_NUM_THREADS 1 --setenv PHASE4B_PARENT_NETNS "$PARENT_NS" \\
  -- /tmp/_venv/bin/python -I -B /tmp/offline_verify4b.py
```

The verifier prints a JSON result and exits nonzero on any failed check. The compact archive contains no individual trade ledger or checkpoint weights.
''',encoding='utf8')
 for _ in range(2):
  p=subprocess.run(['pdflatex','-no-shell-escape','-jobname=phase4b','-interaction=nonstopmode','-halt-on-error','standalone.tex'],cwd=thesis,capture_output=True,text=True,timeout=180)
  if p.returncode:raise RuntimeError('LaTeX compile failed '+p.stdout[-3000:])
 log=(thesis/'phase4b.log').read_text(errors='replace');check('Overfull \\hbox' not in log and 'undefined references' not in log,'LaTeX layout')
 from pdf_layout4b import check as check_pdf
 layout=check_pdf(thesis/'phase4b.pdf');write(out/'PDF_LAYOUT.json',layout)
 included=[p for p in out.rglob('*') if p.is_file() and (p.suffix in ('.md','.json','.npz','.pdf','.tex'))]
 files={p.relative_to(out).as_posix():sha(p) for p in included}
 for n in ('REPORT.md','thesis/phase4b.tex','thesis/standalone.tex','thesis/phase4b.pdf','tables/linked_metrics.json','tables/intervals.json','tables/matching_totals.json','numeric/canonical.npz'):check(n in files,'missing output '+n)
 receipt={'status':'pass','design_sha256':sha(design),'synthetic_only':synthetic_only,'files':files,'counts':{'annual_accounts':len(records),'linked_accounts':len(rows),'daily':int(daily.size),'contrasts':20,'intervals':len(intervals)},'primary':seven}
 if not synthetic_only:receipt.update(annual_lock_sha256=lock['sha256'],diagnostics_sha256=sha(diag_path),analysis_commit_sha256=sha(root/'analysis/COMMIT.json'))
 data=(json.dumps(clean(receipt),sort_keys=True,allow_nan=False)+'\n').encode();target=root/'REPORT_VERIFIED.json'
 if target.exists():
  check(not target.is_symlink() and target.read_bytes()==data,'existing report receipt differs')
 else:
  fd,tmp=tempfile.mkstemp(prefix='.report-',dir=root)
  try:
   with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
   os.link(tmp,target)
  finally:Path(tmp).unlink(missing_ok=True)
 return receipt
