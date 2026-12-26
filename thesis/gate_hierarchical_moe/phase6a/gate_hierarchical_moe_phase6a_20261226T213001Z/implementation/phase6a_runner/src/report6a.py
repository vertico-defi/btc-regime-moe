"""Thesis-oriented Phase 6A reporting from locked aggregate evidence."""
import hashlib,json,os,subprocess,tempfile
from pathlib import Path
import numpy as np
import analysis6a,production6a,scope6a,store6a
from registry6a import POLICIES
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(folder,kind,key):
 folder=ROOT/folder;binding=json.loads((folder/'binding.json').read_text());v=store6a.verify(folder,kind,key,binding)
 if v is None:raise ValueError('missing committed '+kind)
 return v

def run(guard):
 if guard() is not True:raise RuntimeError('resource guard required')
 design,config=production6a.configuration();analysis=load('analysis/registered','phase6a_analysis','registered');diag=load('diagnostics/aggregate','phase6a_diagnostics','aggregate');predictive=load('analysis/predictive_detail','phase6a_predictive_detail','registered');state=load('diagnostics/state','phase6a_state_diagnostics','registered');score=json.loads((ROOT/'receipts/SCORING_VERIFIED.json').read_text());cf=ROOT/'numeric/canonical';cb=json.loads((cf/'binding.json').read_text());canonical=store6a.verify_arrays(cf,'phase6a_canonical','canonical',cb)
 if analysis.get('status')!=scope6a.status('pass_registered_paired_analysis') or diag.get('status')!=scope6a.status('pass_aggregate_diagnostics') or score.get('status')!=scope6a.status('pass_post_lock_scoring') or predictive.get('status')!=scope6a.status('pass_predictive_cohorts') or state.get('status')!=scope6a.status('pass_state_role_diagnostics') or json.loads((ROOT/'receipts/SCORING_COMPLETENESS.json').read_text()).get('status')!=scope6a.status('pass_all_registered_scoring_diagnostics') or json.loads((ROOT/'receipts/DIAGNOSTICS_COMPLETENESS.json').read_text()).get('status')!=scope6a.status('pass_all_registered_expert_and_trade_diagnostics') or canonical is None:raise ValueError('report prerequisites')
 target=ROOT/'review/REPORT_MANIFEST.json'
 if target.exists():
  old=json.loads(target.read_text())
  if old.get('status')!=scope6a.status('pass_report') or old.get('design_sha256')!=design or any(sha(ROOT/name)!=digest for name,digest in old['sha256'].items()):raise ValueError('committed report changed')
  return old
 fits=[load(f'fits/fold{fold}','phase6a_fit',f'fold{fold}') for fold in (1,2,3)];rows=analysis['linked'];pairs=[x for x in analysis['intervals'] if x['block_days']==7];primary=next(x for x in pairs if x['contrast']=='P-G' and x['metric']=='sharpe');secondary=next(x for x in pairs if x['contrast']=='P-GC' and x['metric']=='sharpe')
 def fmt(v):return 'undefined' if v is None else f'{v:.4f}'
 def interpretation(x):
  if x['estimate'] is None or x['lower'] is None or x['upper'] is None:return 'undefined because at least one required statistic was unavailable'
  if x['missing']:return 'inconclusive because some bootstrap draws were undefined'
  if x['lower']>0:return 'positive with a pointwise interval above zero'
  if x['upper']<0:return 'negative with a pointwise interval below zero'
  return 'inconclusive because the interval includes zero'
 lines=['# Phase 6A — regime specialization','',f"Primary linked P − G Sharpe difference: {fmt(primary['estimate'])}, seven-day 95% interval [{fmt(primary['lower'])}, {fmt(primary['upper'])}]: {interpretation(primary)}.",f"Secondary linked P − GC Sharpe difference: {fmt(secondary['estimate'])}, interval [{fmt(secondary['lower'])}, {fmt(secondary['upper'])}]: {interpretation(secondary)}.",'','Retrospective chronological walk-forward results; gross midpoint execution with zero fees, funding and slippage. Seeds share the same history. Intervals are pointwise and conditional on the fitted models.','', '| Linked policy | Gross return | Sharpe | Maximum drawdown | Turnover |','|---|---:|---:|---:|---:|']
 if scope6a.fixture(ROOT):lines.insert(1,'**SYNTHETIC FIXTURE — not scientific evidence.**')
 for name in POLICIES:
  subset=[x for x in rows if x['policy']==name]
  if len(subset)!=3:raise ValueError('linked report rows')
  values=[]
  for field in ('gross_return','sharpe','max_drawdown','turnover'):
   v=[x[field] for x in subset];values.append(None if any(z is None for z in v) else sum(v)/3)
  lines.append('| '+name+' | '+' | '.join(fmt(v) for v in values)+' |')
 lines+=['','## Annual mean metrics','','| Year | Policy | Gross return | Sharpe | Maximum drawdown | Turnover |','|---|---|---:|---:|---:|---:|']
 for year in (2023,2024,2025):
  for name in POLICIES:
   subset=[x for x in analysis['annual'] if x['year']==year and x['policy']==name]
   if len(subset)!=3:raise ValueError('annual report rows')
   vals=[]
   for field in ('gross_return','sharpe','max_drawdown','turnover'):
    x=[r[field] for r in subset];vals.append(None if any(v is None for v in x) else sum(x)/3)
   lines.append('| '+str(year)+' | '+name+' | '+' | '.join(fmt(v) for v in vals)+' |')
 lines+=['','## Seven-day paired comparisons','','| Difference | Metric | Estimate | Lower | Upper | Defined draws |','|---|---|---:|---:|---:|---:|']
 for row in pairs:lines.append(f"| {row['contrast']} | {row['metric']} | {fmt(row['estimate'])} | {fmt(row['lower'])} | {fmt(row['upper'])} | {row['defined']}/5000 |")
 lines+=['','## Expert contribution','', 'Head neutralization counts are forecast and raw-call diagnostics; they do not represent counterfactual portfolio returns. Counts can overlap across heads.','', '| Expert | P calls enabled | P calls vetoed | P flips | Changes when P available | Cells with changes on at least 2 dates |','|---|---:|---:|---:|---:|---:|']
 totals=[]
 for j in range(6):
  a=[cell['ablations']['P']['neutral'][j] for cell in diag['cells']];v=[sum(x[k] for x in a) for k in ('entries_enabled','calls_vetoed','flips','changed_when_original_available')];totals.append(v);date_cells=sum(x['changed_dates']>=2 for x in a);lines.append('| E'+str(j+1)+' | '+' | '.join(map(str,v+[date_cells]))+' |')
 lines+=['','## State occupancy and support','','| Fold | Role | Origins | Mean posterior entropy | Mean dominant mass | Contiguous switches |','|---:|---|---:|---:|---:|---:|']
 for x in state['rows']:lines.append(f"| {x['fold']} | {x['stage']} | {x['rows']} | {fmt(x['entropy_mean'])} | {fmt(x['dominant_mass_mean'])} | {x['contiguous_switches']} |")
 lines+=['','Fitted emission descriptions are fold-specific and use the original feature units. Each state is described by the mean and standard deviation of log volatility and signed displacement; state numbers are not aligned across folds.','','| Fold | State | Log volatility mean | Log volatility SD | Signed displacement mean | Signed displacement SD |','|---:|---:|---:|---:|---:|---:|']
 for emission in state['emissions']:
  for k in range(6):
   m=emission['state_mean_original_units'][k];s=emission['state_std_original_units'][k];lines.append(f"| {emission['fold']} | {k} | {fmt(m[0])} | {fmt(s[0])} | {fmt(m[1])} | {fmt(s[1])} |")
 for fold in (1,2,3):
  f=fits[fold-1];g=sum(x['reason']=='supported' for x in f['support_records'] if x['kind']=='G');h=sum(x['reason']=='supported' for x in f['support_records'] if x['kind']=='H');ss=sum(x['reason']=='supported' for x in f['support_records'] if x['kind']=='S');lines.append(f'Fold {fold}: supported global heads {g}/6; hard state-head responses {h}/36; soft state-head responses {ss}/36; GC alpha {fmt(f["alpha"]["alpha"])}.')
 pgll=next(x for x in pairs if x['contrast']=='P-G' and x['metric']=='log_loss');pgcll=next(x for x in pairs if x['contrast']=='P-GC' and x['metric']=='log_loss');lines.append(f"Predictive P − G log-loss difference: {fmt(pgll['estimate'])} [{fmt(pgll['lower'])}, {fmt(pgll['upper'])}]; P − GC: {fmt(pgcll['estimate'])} [{fmt(pgcll['lower'])}, {fmt(pgcll['upper'])}]. Lower is better.")
 lines+=['','The neutralized-head counts are pooled across folds and seeds, which share market dates. A change in the raw call alone does not establish a causal or tradable advantage. The data in the diagnostic tables should be examined for date concentration, support and exposure differences before proposing a learned gate.','','G uses global gains fitted on W. GC shrinks G using C. H and S fit hard and soft state memberships respectively; P pools supported S gains toward G by effective-date mass. All heads retain equal 1/6 allocation, and all inferences use filtered state probabilities. No new learned gating network is evaluated.','','See the accompanying JSON tables for all annual and linked seed paths, 42 intervals, support/fallback records, score denominators and matched-fill diagnostics.']
 report='\n'.join(lines)+'\n'
 with tempfile.TemporaryDirectory(prefix='phase6a-report-',dir=ROOT/'tmp') as tmp:
  d=Path(tmp);(d/'figures').mkdir();(d/'tables').mkdir();(d/'thesis').mkdir();(d/'figure_sources').mkdir();(d/'REPORT.md').write_text(report)
  for name,value in (('annual',analysis['annual']),('linked',analysis['linked']),('intervals',analysis['intervals']),('diagnostics',diag),('scoring_summary',score),('predictive_detail',predictive),('state',state),('fits',fits)):(d/'tables'/f'{name}.json').write_text(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n')
  (d/'CONTROL_SPEC.json').write_text(json.dumps({'policy_order':list(POLICIES),'alphas':[float(x['alpha']['alpha']) for x in fits],'equal_weights':[1/6]*6,'primary':'P-G linked Sharpe','costs':0,'scope':'synthetic_only' if scope6a.fixture(ROOT) else 'production'},sort_keys=True,indent=2)+'\n');(d/'figure_sources/report6a.py').write_bytes(Path(__file__).read_bytes())
  import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
  fig,axes=plt.subplots(1,3,figsize=(11,3.8),constrained_layout=True)
  for fi,ax in enumerate(axes):
   image=ax.imshow(np.asarray(fits[fi]['pooled']),vmin=0,vmax=2,aspect='auto',cmap='viridis');ax.set_title(f'Fold {fi+1} pooled gains');ax.set_xlabel('State');ax.set_ylabel('Expert');ax.set_yticks(range(6),[f'E{i}' for i in range(1,7)])
   for rec in fits[fi]['support_records']:
    if rec['kind']=='S' and rec['state'] is not None and rec['reason']!='supported':ax.text(rec['state'],rec['expert']-1,'×',ha='center',va='center',color='white',fontsize=8)
  fig.colorbar(image,ax=axes,label='gain');fig.savefig(d/'figures/gains_fallback.pdf',metadata={'CreationDate':None,'ModDate':None});plt.close(fig)
  fig,(ax,axc)=plt.subplots(1,2,figsize=(10,4),constrained_layout=True)
  for name in POLICIES:
   bins=[{'n':0,'p':0.,'y':0} for _ in range(10)]
   for cell in score['cells']:
    x=next(x for x in cell['policies'] if x['policy']==name)
    for i,b in enumerate(x['reliability']):bins[i]['n']+=b['count'];bins[i]['p']+=b['probability_sum'];bins[i]['y']+=b['upper_count']
   points=[b for b in bins if b['n']];ax.plot([b['p']/b['n'] for b in points],[b['y']/b['n'] for b in points],marker='o',label=name)
  ax.plot([0,1],[0,1],'k--',linewidth=.8);ax.set(xlabel='Mean predicted probability',ylabel='Observed upper fraction',title='Screened-hit calibration');ax.legend(ncol=3,fontsize=8)
  confidence=[]
  for j,name in enumerate(POLICIES):
   values=[cell['mixture_scopes']['screened_hits'][j] for cell in predictive['cells']];den=sum(x['count'] for x in values);confidence.append(sum(x['mean_absolute_confidence']*x['count'] for x in values if x['mean_absolute_confidence'] is not None)/den if den else np.nan)
  axc.bar(range(5),confidence);axc.set_xticks(range(5),POLICIES);axc.set(ylabel='Mean |p - 0.5|',title='Screened-hit confidence');fig.savefig(d/'figures/calibration.pdf',metadata={'CreationDate':None,'ModDate':None});plt.close(fig)
  fig,ax=plt.subplots(figsize=(8,4),constrained_layout=True);wealth=np.cumprod(1+canonical['daily'],axis=0)
  for j,name in enumerate(POLICIES):ax.plot(np.mean(wealth[:,:,j],axis=1),label=name)
  ax.set(xlabel='Linked UTC day (2023–2025)',ylabel='Mean gross wealth',title='Linked annual accounts');ax.legend(ncol=5,fontsize=8);fig.savefig(d/'figures/wealth.pdf',metadata={'CreationDate':None,'ModDate':None});plt.close(fig)
  fig,ax=plt.subplots(figsize=(7,4.5),constrained_layout=True);es=[x for x in pairs if x['metric']=='sharpe']
  for i,x in enumerate(es):
   if x['estimate'] is not None and x['lower'] is not None and x['upper'] is not None:ax.plot([x['lower'],x['upper']],[i,i],color='C0');ax.plot(x['estimate'],i,'o',color='C0')
  ax.axvline(0,color='black',linestyle='--',linewidth=.8);ax.set_yticks(range(len(es)),[x['contrast'] for x in es]);ax.set(xlabel='Linked Sharpe difference; 95% interval',title='Seven-day paired intervals');fig.savefig(d/'figures/paired_intervals.pdf',metadata={'CreationDate':None,'ModDate':None});plt.close(fig)
  fig,ax=plt.subplots(figsize=(7,4),constrained_layout=True);calls=[];fills=[]
  for name in POLICIES:
   a=[x['account_summaries'][name] for x in diag['cells']];calls.append(sum(x['long_calls']+x['short_calls'] for x in a));fills.append(sum(x['fills'] for x in a))
  xx=np.arange(5);ax.bar(xx-.2,calls,width=.4,label='Nonzero raw calls');ax.bar(xx+.2,fills,width=.4,label='Actual fills');ax.set_xticks(xx,POLICIES);ax.set(ylabel='Count, pooled over fold and seed',title='Call-to-fill comparison');ax.legend();fig.savefig(d/'figures/calls_fills.pdf',metadata={'CreationDate':None,'ModDate':None});plt.close(fig)
  body=r'''\section{Regime specialization of economic signals}
This retrospective walk-forward experiment compares global, globally shrunk, hard-state-trained, soft-state-trained, and partially pooled directional experts using fixed equal allocation and causal six-state posteriors. All policies share inherited breakout probabilities and zero-cost midpoint execution. Seed histories overlap and do not provide independent market samples.
\begin{table}[htbp]\centering\small\begin{tabular}{lrrrr}\hline Policy & Return & Sharpe & Max drawdown & Turnover \\\hline
'''
  for name in POLICIES:
   subset=[x for x in rows if x['policy']==name];vals=[]
   for field in ('gross_return','sharpe','max_drawdown','turnover'):
    v=[x[field] for x in subset];vals.append(None if any(z is None for z in v) else sum(v)/3)
   body+=name+' & '+' & '.join(fmt(v) for v in vals)+r' \\'+'\n'
  body+=r'''\hline\end{tabular}\caption{Mean linked account metrics across three matched seeds.}\end{table}
'''+f"The primary pooled-minus-global Sharpe difference was {fmt(primary['estimate'])} with seven-day 95\\% interval [{fmt(primary['lower'])}, {fmt(primary['upper'])}]. The pooled-minus-globally-shrunk comparison was {fmt(secondary['estimate'])} [{fmt(secondary['lower'])}, {fmt(secondary['upper'])}]. Intervals are pointwise and conditional on the fitted models.\n"
  for name,caption in (('gains_fallback','Pooled gains by state and expert; crosses mark fallback.'),('calibration','Screened-hit calibration.'),('wealth','Linked gross wealth.'),('paired_intervals','Paired Sharpe effects and intervals.'),('calls_fills','Raw calls and actual fills.')):body+=r'\begin{figure}[htbp]\centering\includegraphics[width=.9\linewidth]{../figures/'+name+r'.pdf}\caption{'+caption+r'}\end{figure}'+'\n'
  body+='Expert neutralization changes raw predictions and calls only; it is not a counterfactual portfolio-return estimate. Regime support, selective exposure, near-identical paths and temporal dependence limit mechanistic interpretation. No learned hierarchical gate is tested.\n'
  (d/'thesis/phase6a.tex').write_text(body);(d/'thesis/main.tex').write_text('\\documentclass{article}\n\\usepackage{graphicx}\n\\usepackage[margin=1in]{geometry}\n\\pdfinfoomitdate=1\n\\begin{document}\n\\input{phase6a.tex}\n\\end{document}\n');env={**os.environ,'SOURCE_DATE_EPOCH':'1798329600'}
  for _ in range(2):
   p=subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error','-no-shell-escape','main.tex'],cwd=d/'thesis',env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=180)
   if p.returncode:raise RuntimeError('LaTeX failed '+p.stdout.decode(errors='replace')[-2500:])
  log=(d/'thesis/main.log').read_text(errors='replace')
  if 'Overfull \\hbox' in log or 'Overfull \\vbox' in log:raise ValueError('overfull thesis layout')
  (d/'thesis/main.pdf').rename(d/'thesis/phase6a.pdf');files=['review/REPORT.md','review/CONTROL_SPEC.json']+[f'review/tables/{n}.json' for n in ('annual','linked','intervals','diagnostics','scoring_summary','predictive_detail','state','fits')]+['review/figure_sources/report6a.py']+[f'review/figures/{n}.pdf' for n in ('gains_fallback','calibration','wealth','paired_intervals','calls_fills')]+['review/thesis/phase6a.tex','review/thesis/main.tex','review/thesis/phase6a.pdf']
  for name in files:store6a.put_once(ROOT/name,(d/Path(name).relative_to('review')).read_bytes())
 value={'status':scope6a.status('pass_report'),'design_sha256':design,'config_sha256':config,'files':files,'sha256':{name:sha(ROOT/name) for name in files},'latex_shell_escape':'disabled','visual_inspection':'pending independent rendering check'};store6a.put_once(target,store6a.encode(value));return value
