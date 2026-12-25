"""Generate Phase 4A research report from verified aggregate tables and diagnostics.

This component does not write scientific completion receipts.
"""
import csv,json,math,os,subprocess
from collections import defaultdict
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from inputs4a import ROOT
from feature_stage4a import sha,atomic
from registry4a import CONDITIONS,ARMS,SCREENS

METRICS=('gross_return','sharpe','max_drawdown','turnover')
POLICIES=[(c,a,s) for c in CONDITIONS for a in ARMS for s in SCREENS]

def _meanstd(values):
 if len(values)!=3 or any(v is None or not np.isfinite(v) for v in values):return None,None
 return float(np.mean(values)),float(np.std(values,ddof=1))
def _fmt(v,n=4):return 'NA' if v is None or not np.isfinite(v) else f'{v:.{n}f}'
def _summary(records,years=False):
 out=[]
 for year in ((2023,2024,2025) if years else (None,)):
  for c,a,s in POLICIES:
   rows=[r for r in records if (r['condition'],r['arm'],r['screen'])==(c,a,s) and (year is None or r['year']==year)]
   if len(rows)!=3 or {r['seed'] for r in rows}!={42,43,44}:raise ValueError('incomplete seed/policy result')
   item={'year':year,'condition':c,'arm':a,'screen':s,'alias':c=='X2' and a=='F'}
   for metric in METRICS:item[metric],item[metric+'_seed_sd']=_meanstd([r[metric] for r in rows])
   out.append(item)
 return out

def _table(path,rows):
 if not rows:return
 with path.open('w',newline='',encoding='utf8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def _diag():
 results=[]
 for fold in (1,2,3):
  for seed in (42,43,44):
   root=ROOT/'review/diagnostics';p=root/f'fold{fold}_seed{seed}.json';m=json.loads((root/f'fold{fold}_seed{seed}_COMMIT.json').read_text())
   if m.get('status')!='pass_intermediate' or sha(p)!=m['sha256'] or sha(ROOT/f'cells/fold{fold}_seed{seed}/COMMIT.json')!=m['cell_commit_sha256'] or sha(ROOT/f'forecasts/fold{fold}_seed{seed}/COMMIT.json')!=m['forecast_commit_sha256']:raise ValueError('diagnostic commit mismatch')
   d=json.loads(p.read_text())
   if (d['fold'],d['seed'])!=(fold,seed) or d.get('E_scored_after_account_verification') is not True:raise ValueError('diagnostic identity')
   results.append(d)
 return results

def _interval(rows,screen,name,width=7):
 found=[x for x in rows if (x['screen'],x['contrast'],x['block_days'])==(screen,name,width)]
 if len(found)!=1:raise ValueError('missing registered comparison')
 return found[0]

def _figures(rows,diags,summary):
 figdir=ROOT/'review/figures';figdir.mkdir(parents=True,mode=0o700,exist_ok=True)
 selected=[r for r in rows if r['screen']=='p20' and r['block_days']==7 and r['estimate'] is not None and r['lower'] is not None and r['upper'] is not None]
 fig,ax=plt.subplots(figsize=(10,max(5,len(selected)*.28)))
 for i,r in enumerate(selected):
  color='tab:red' if r['contrast']=='D_X2_minus_X1' else 'tab:blue';ax.plot([r['lower'],r['upper']],[i,i],color=color);ax.scatter(r['estimate'],i,color=color,s=12)
 ax.axvline(0,color='black',lw=.8);ax.set_yticks(range(len(selected)),[r['contrast'] for r in selected],fontsize=6);ax.invert_yaxis();ax.set_xlabel('Paired linked Sharpe difference, 95% interval');fig.tight_layout();fig.savefig(figdir/'intervals.pdf');plt.close(fig)
 gate=defaultdict(list)
 for d in diags:
  for r in d['gating']:
   if r['arm'] in ('A','N'):gate[(r['condition'],r['arm'])].append(r['mean_weights'])
 keys=[(c,a) for c in CONDITIONS for a in ('A','N')];mat=np.array([np.mean(gate[k],axis=0) for k in keys]);fig,ax=plt.subplots(figsize=(7,4));im=ax.imshow(mat,aspect='auto',vmin=0,vmax=1,cmap='viridis');ax.set_yticks(range(len(keys)),['|'.join(k) for k in keys]);ax.set_xticks(range(4),['Expert 1','Expert 2','Expert 3','Expert 4']);fig.colorbar(im,ax=ax,label='Mean gate weight');fig.tight_layout();fig.savefig(figdir/'gating.pdf');plt.close(fig)
 trade=defaultdict(list)
 for d in diags:
  for r in d['trade_summary']:trade[(r['condition'],r['arm'],r['screen'])].append(r['fills'])
 keys=[(c,a,'p20') for c in CONDITIONS for a in ARMS];fig,ax=plt.subplots(figsize=(9,4));ax.bar(range(len(keys)),[np.mean(trade[k]) for k in keys]);ax.set_xticks(range(len(keys)),['|'.join(k[:2]) for k in keys],rotation=45,ha='right');ax.set_ylabel('Mean annual fills across cells');fig.tight_layout();fig.savefig(figdir/'fills.pdf');plt.close(fig)
 cov=json.loads((ROOT/'feature_summary.json').read_text())['fold_common_counts'];fig,ax=plt.subplots(figsize=(7,4));width=.25
 for i,fold in enumerate(('1','2','3')):ax.bar(np.arange(4)+(i-1)*width,[cov[fold][k] for k in ('A','B','C','E')],width,label='Fold '+fold)
 ax.set_xticks(range(4),['A','B','C','E']);ax.set_ylabel('Common eligible minutes');ax.legend();fig.tight_layout();fig.savefig(figdir/'coverage.pdf');plt.close(fig)

def _more_figures(diags,annual_summary,daily):
 from inference4a import INDEX
 from datetime import datetime
 import matplotlib.dates as mdates
 figdir=ROOT/'review/figures'
 feature=json.loads((ROOT/'review/diagnostics/feature_diagnostics.json').read_text())
 rows=feature['features'];fig,axes=plt.subplots(4,4,figsize=(11,9))
 for i,ax in enumerate(axes.flat):
  name='u'+str(i+1) if i<8 else 'l'+str(i-7);v=[r for r in rows if r['feature']==name];v.sort(key=lambda x:x['year'])
  ax.plot([x['year'] for x in v],[x['q50'] for x in v],marker='o',ms=2);ax.set_title(name);ax.tick_params(labelsize=6)
 fig.suptitle('Median raw inputs by year');fig.tight_layout();fig.savefig(figdir/'feature_drift.pdf');plt.close(fig)
 support=json.loads((ROOT/'supervised_support.json').read_text())['records'];fig,ax=plt.subplots(figsize=(7,4));keys=('A_fit','A_validation','B_fit','B_validation','C');xx=np.arange(len(keys));width=.25
 for i,r in enumerate(support):ax.bar(xx+(i-1)*width,[r['common_training_support'][k]['hits'] for k in keys],width,label='Fold '+str(r['fold']))
 ax.set_yscale('log');ax.set_ylabel('Observed directional hits (log scale)');ax.set_xticks(xx,keys,rotation=25,ha='right');ax.legend();fig.tight_layout();fig.savefig(figdir/'support.pdf');plt.close(fig)
 corr=defaultdict(list)
 for d in diags:
  for r in d['diversity']:corr[(r['condition'],r['expert_i'],r['expert_j'])].append(r['forecast_correlation'])
 pairs=[(i,j) for i in range(1,5) for j in range(i+1,5)]
 def avg(v):return float(np.mean(v)) if v and all(x is not None and np.isfinite(x) for x in v) else np.nan
 mat=np.array([[avg(corr[(c,i,j)]) for i,j in pairs] for c in CONDITIONS]);fig,ax=plt.subplots(figsize=(8,3));im=ax.imshow(mat,aspect='auto',vmin=-1,vmax=1,cmap='coolwarm');ax.set_yticks(range(4),CONDITIONS);ax.set_xticks(range(6),[f'{i}-{j}' for i,j in pairs]);fig.colorbar(im,ax=ax,label='Mean expert probability correlation');fig.tight_layout();fig.savefig(figdir/'expert_correlation.pdf');plt.close(fig)
 pairs=[(('X1','N'),('X2','N')),(('X1','A'),('X2','A')),(('X2','N'),('X2','A')),(('X3','N'),('X3','A')),(('X3','N'),('X2','N'))];rates=[]
 for a,b in pairs:
  left='|'.join((*a,'p20'));right='|'.join((*b,'p20'));values=[]
  for d in diags:
   for r in d['matching']:
    if (r['left'],r['right'])==(left,right):
     n=r['common']+r['left_only']+r['right_only'];values.append(r['opposite']/n if n else None)
  rates.append(avg(values))
 fig,ax=plt.subplots(figsize=(8,4));ax.bar(range(len(pairs)),rates);ax.set_xticks(range(len(pairs)),[a[0]+a[1]+' / '+b[0]+b[1] for a,b in pairs],rotation=30,ha='right');ax.set_ylabel('Opposite entry fraction of union');fig.tight_layout();fig.savefig(figdir/'disagreement.pdf');plt.close(fig)
 fig,ax=plt.subplots(figsize=(5,5));ax.plot([0,1],[0,1],color='black',ls='--',lw=.8)
 for c in CONDITIONS:
  bins=[]
  for i in range(10):
   v=[r for d in diags for r in d['reliability'] if r['condition']==c and r['arm']=='N' and r['screen']=='p20' and r['version']=='raw' and r['kind']=='direction' and r['bin']==i and r['count']]
   count=sum(x['count'] for x in v)
   if count:bins.append((sum(x['count']*x['mean_probability'] for x in v)/count,sum(x['count']*x['observed_fraction'] for x in v)/count))
  if bins:ax.plot(*np.array(bins).T,marker='o',ms=2,label=c)
 ax.set_xlabel('Mean predicted upper-first probability');ax.set_ylabel('Observed upper-first fraction');ax.legend();fig.tight_layout();fig.savefig(figdir/'calibration.pdf');plt.close(fig)
 exposure=defaultdict(list)
 for d in diags:
  for r in d['trade_summary']:
   if r['screen']=='p20':exposure[(r['condition'],r['arm'])].append(r['exposure_fraction'])
 keys=[(c,a) for c in CONDITIONS for a in ARMS];fig,ax=plt.subplots(figsize=(9,4));ax.bar(range(12),[avg(exposure[k]) for k in keys]);ax.set_xticks(range(12),['|'.join(k) for k in keys],rotation=40,ha='right');ax.set_ylabel('Mean fraction of year exposed');fig.tight_layout();fig.savefig(figdir/'exposure.pdf');plt.close(fig)
 days=np.arange(len(daily));fig,axes=plt.subplots(2,1,figsize=(9,7),sharex=True)
 for c in CONDITIONS:
  j=INDEX[(c,'N','p20')]
  for seed in range(3):
   wealth=np.cumprod(1+daily[:,seed,j]);axes[0].plot(days,wealth,alpha=.55,label=c if seed==0 else None);axes[1].plot(days,1-wealth/np.maximum(1,np.maximum.accumulate(wealth)),alpha=.55)
 axes[0].set_ylabel('Gross wealth');axes[0].legend();axes[1].set_ylabel('Daily-close drawdown');axes[1].set_xlabel('UTC day from 2023-01-01');fig.tight_layout();fig.savefig(figdir/'wealth.pdf');plt.close(fig)
 fig,ax=plt.subplots(figsize=(9,4))
 for c in CONDITIONS:
  j=INDEX[(c,'N','p20')]
  for seed in range(3):
   wealth=np.cumprod(1+daily[:,seed,j]);ax.plot(days,1-wealth/np.maximum(1,np.maximum.accumulate(wealth)),alpha=.55,label=c if seed==0 else None)
 ax.set_ylabel('Daily-close drawdown');ax.set_xlabel('UTC day from 2023-01-01');ax.legend();fig.tight_layout();fig.savefig(figdir/'drawdown.pdf');plt.close(fig)
 keys=[(c,a) for c in CONDITIONS for a in ('A','N')];mat=[]
 for c,a in keys:
  mat.append([next((float(r['sharpe']) if r['sharpe'] is not None else np.nan for r in annual_summary if (r['year'],r['condition'],r['arm'],r['screen'])==(y,c,a,'p20')),np.nan) for y in (2023,2024,2025)])
 fig,ax=plt.subplots(figsize=(6,4));im=ax.imshow(np.array(mat),aspect='auto',cmap='coolwarm');ax.set_yticks(range(8),['|'.join(k) for k in keys]);ax.set_xticks(range(3),['2023','2024','2025']);fig.colorbar(im,ax=ax,label='Mean annual Sharpe');fig.tight_layout();fig.savefig(figdir/'annual_metrics.pdf');plt.close(fig)
 fig,ax=plt.subplots(figsize=(10,2));ax.axis('off');texts=['Common price and L1 clock','B0 / B1 / B3 experts','F / A / N aggregation','Native / p20 screens','Independent accounts'];xs=np.linspace(.09,.91,len(texts))
 for x,text in zip(xs,texts):ax.text(x,.5,text,ha='center',va='center',fontsize=8,bbox={'boxstyle':'round','fc':'#e9eff7'})
 for a,b in zip(xs[:-1],xs[1:]):ax.annotate('',xy=(b-.08,.5),xytext=(a+.08,.5),arrowprops={'arrowstyle':'->'})
 fig.tight_layout();fig.savefig(figdir/'diagram.pdf');plt.close(fig)
 fig,ax=plt.subplots(figsize=(9,3));colors={'A':'#4c78a8','B':'#f58518','C':'#54a24b','E':'#e45756'}
 for fold in (1,2,3):
  year=2022+fold;intervals={'A':(datetime(2022,1,1),datetime(year-1,8,1)),'B':(datetime(year-1,8,1),datetime(year-1,11,1)),'C':(datetime(year-1,11,1),datetime(year,1,1)),'E':(datetime(year,1,1),datetime(year+1,1,1))}
  for name,(left,right) in intervals.items():ax.barh(fold,mdates.date2num(right)-mdates.date2num(left),left=mdates.date2num(left),height=.6,color=colors[name],label=name if fold==1 else None)
 ax.xaxis_date();ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y'));ax.set_yticks((1,2,3),['Fold 1','Fold 2','Fold 3']);ax.legend(ncol=4);fig.tight_layout();fig.savefig(figdir/'timeline.pdf');plt.close(fig)

def _daily(design_hash):
 from evaluation4a import _cell
 return np.concatenate([np.stack([_cell(fold,seed,design_hash)[0].T for seed in (42,43,44)],axis=1) for fold in (1,2,3)],axis=0)

def _diagnostic_tables(diags):
 def avg(values):return float(np.mean(values)) if values and all(v is not None and np.isfinite(v) for v in values) else None
 gate=[];trade=[];diversity=[];matches=[];scoring=[];expert_scoring=[];gate_context=[]
 for cond in CONDITIONS:
  for arm in ARMS:
   rows=[r for d in diags for r in d['gating'] if (r['condition'],r['arm'])==(cond,arm)]
   gate.append({'condition':cond,'arm':arm,'mean_entropy':avg([r['mean_entropy'] for r in rows]),'mean_effective_experts':avg([r['mean_effective_experts'] for r in rows]),'mean_max_weight':avg([r['mean_max_weight'] for r in rows]),**{f'weight_{i+1}':avg([r['mean_weights'][i] for r in rows]) for i in range(4)}})
   for screen in SCREENS:
    rows=[r for d in diags for r in d['trade_summary'] if (r['condition'],r['arm'],r['screen'])==(cond,arm,screen)]
    trade.append({'condition':cond,'arm':arm,'screen':screen,'alias':cond=='X2' and arm=='F','mean_annual_breakout_passes':avg([r['breakout_passes'] for r in rows]),'mean_annual_fills':avg([r['fills'] for r in rows]),'mean_exposure_fraction':avg([r['exposure_fraction'] for r in rows]),'mean_annual_hit_log_wealth':avg([r['exits']['hit']['log_wealth'] for r in rows]),'mean_annual_timeout_log_wealth':avg([r['exits']['timeout']['log_wealth'] for r in rows]),'mean_annual_gap_log_wealth':avg([r['exits']['gap']['log_wealth'] for r in rows])})
    rows=[r for d in diags for r in d['prediction'] if (r['condition'],r['arm'],r['screen'],r['version'])==(cond,arm,screen,'raw')]
    scoring.append({'condition':cond,'arm':arm,'screen':screen,'mean_direction_log_loss':avg([r['direction_log_loss'] for r in rows]),'mean_direction_brier':avg([r['direction_brier'] for r in rows]),'mean_joint_log_loss':avg([r['joint_log_loss'] for r in rows]),'mean_joint_brier':avg([r['joint_brier'] for r in rows])})
  for expert in range(1,5):
   for screen in ('all','native','p20'):
    rows=[r for d in diags for r in d.get('expert_prediction',[]) if (r['condition'],r['expert'],r['screen'])==(cond,expert,screen)]
    expert_scoring.append({'condition':cond,'expert':expert,'screen':screen,'mean_direction_log_loss':avg([r['direction_log_loss'] for r in rows]),'mean_direction_brier':avg([r['direction_brier'] for r in rows]),'mean_accuracy':avg([r['accuracy'] for r in rows]),'mean_precision_upper':avg([r['precision_upper'] for r in rows]),'mean_recall_upper':avg([r['recall_upper'] for r in rows]),'mean_F1_upper':avg([r['F1_upper'] for r in rows]),'observed_hits':sum(r['hits'] for r in rows)})
  for arm in ARMS:
   for context in ('trend_nonnegative','trend_negative','imbalance_nonnegative','imbalance_negative','reversion_active','reversion_inactive'):
    rows=[r for d in diags for r in d.get('gate_context',[]) if (r['condition'],r['arm'],r['context'])==(cond,arm,context)];usable=[r for r in rows if r['mean_weights'] is not None]
    gate_context.append({'condition':cond,'arm':arm,'context':context,'total_rows':sum(r['rows'] for r in rows),**{f'weight_{i+1}':avg([r['mean_weights'][i] for r in usable]) for i in range(4)}})
  for i in range(1,5):
   for j in range(i+1,5):
    rows=[r for d in diags for r in d['diversity'] if (r['condition'],r['expert_i'],r['expert_j'])==(cond,i,j)]
    diversity.append({'condition':cond,'expert_i':i,'expert_j':j,'mean_forecast_correlation':avg([r['forecast_correlation'] for r in rows]),'mean_residual_correlation':avg([r['residual_correlation'] for r in rows]),'mean_direction_disagreement':avg([r['direction_disagreement'] for r in rows])})
 keys=sorted({(r['left'],r['right']) for d in diags for r in d['matching']})
 for left,right in keys:
  rows=[r for d in diags for r in d['matching'] if (r['left'],r['right'])==(left,right)]
  matches.append({'left':left,'right':right,**{k:sum(r[k] for r in rows) for k in ('common','left_only','right_only','opposite','left_replacements_while_right_occupied_or_pending')}})
 return {'gating_summary.csv':gate,'gate_context_summary.csv':gate_context,'trading_summary.csv':trade,'diversity_summary.csv':diversity,'matching_summary.csv':matches,'scoring_summary.csv':scoring,'expert_scoring_summary.csv':expert_scoring}

def run():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('report generation requires guard')
 design_path=ROOT/'DESIGN_FROZEN.json';design=json.loads(design_path.read_text())
 evpath=ROOT/'evaluation_intermediate.json';ev=json.loads(evpath.read_text())
 if ev.get('design_sha256')!=sha(design_path):raise ValueError('report design identity')
 if ev.get('status')!='pass_intermediate' or (ev['annual_canonical'],ev['linked_canonical'],ev['daily_canonical'],ev['contrasts'],ev['intervals'])!=(198,66,72336,44,132):raise ValueError('incomplete evaluation')
 for name,want in ev['tables'].items():
  if sha(ROOT/'review/tables'/name)!=want:raise ValueError('aggregate table identity mismatch')
 annual=json.loads((ROOT/'review/tables/annual.json').read_text());linked=json.loads((ROOT/'review/tables/linked.json').read_text());intervals=json.loads((ROOT/'review/tables/intervals.json').read_text());sensitivity=json.loads((ROOT/'review/tables/sensitivity.json').read_text());slice_2425=json.loads((ROOT/'review/tables/slice_2024_2025.json').read_text());diags=_diag()
 post=json.loads((ROOT/'review/diagnostics/postdiagnostics_COMMIT.json').read_text())
 if post.get('status')!='pass_intermediate' or post.get('design_sha256')!=ev['design_sha256']:raise ValueError('post-account diagnostics not verified')
 for name,want in {**post['files'],**post['cells']}.items():
  if sha(ROOT/name)!=want:raise ValueError('post-account diagnostic input mismatch')
 if len(diags)!=9 or len(intervals)!=132:raise ValueError('incomplete results')
 summary=_summary(linked);annual_summary=_summary(annual,years=True);slice_summary=_summary(slice_2425);_table(ROOT/'review/tables/linked_summary.csv',summary);_table(ROOT/'review/tables/annual_summary.csv',annual_summary);_table(ROOT/'review/tables/slice_2024_2025_summary.csv',slice_summary)
 diagnostic_tables=_diagnostic_tables(diags)
 model_data=json.loads((ROOT/'review/diagnostics/model_diagnostics.json').read_text())['models'];model_summary=[]
 for cond in CONDITIONS:
  for name in ('E1','E2','E3','E4','A','N'):
   rows=[r for r in model_data if (r['condition'],r['model'])==(cond,name)]
   if rows:model_summary.append({'condition':cond,'model':name,'models':len(rows),'mean_best_epoch':float(np.mean([r['best_epoch'] for r in rows])),'mean_final_epoch':float(np.mean([r['final_epoch'] for r in rows])),'cap_hits':sum(int(r['cap_hit']) for r in rows),'mean_selected_validation_loss':float(np.mean([r['selected_validation_loss'] for r in rows]))})
 diagnostic_tables['model_summary.csv']=model_summary
 for name,rows in diagnostic_tables.items():_table(ROOT/'review/tables'/name,rows)
 daily=_daily(ev['design_sha256']);_figures(intervals,diags,summary);_more_figures(diags,annual_summary,daily)
 names=['D_X2_minus_X1','D_X2','D_X1','N_X2_minus_X1','A_X2_minus_X1','NminusF_X2'];primary=[_interval(intervals,'p20',n) for n in names]
 first=primary[0];interpret='undefined' if first['estimate'] is None else ('inconclusive' if first['lower'] is None or first['upper'] is None or first['lower']<=0<=first['upper'] else 'above zero' if first['lower']>0 else 'below zero')
 md=['# Phase 4A: information and routing','',f"The primary p20 interaction D(X2) − D(X1) is {_fmt(first['estimate'])}, with paired seven-day 95% interval [{_fmt(first['lower'])}, {_fmt(first['upper'])}]; interpretation: {interpret}.",'','These are gross-of-costs retrospective results on previously examined years. Seeds share dates. Intervals are pointwise and conditional on fitted paths; no refitting or multiplicity adjustment is performed.','', '## Primary comparison and components','','| Comparison | Estimate | Lower | Upper | Valid draws |','|---|---:|---:|---:|---:|']
 for r in primary:md.append(f"| {r['contrast']} | {_fmt(r['estimate'])} | {_fmt(r['lower'])} | {_fmt(r['upper'])} | {r['valid']} |")
 native=_interval(intervals,'native','D_X2_minus_X1');sens=next(r for r in sensitivity if r['screen']=='p20' and r['contrast']=='D_X2_minus_X1')
 md += ['',f"Native-screen interaction: {_fmt(native['estimate'])} [{_fmt(native['lower'])}, {_fmt(native['upper'])}]. Annual primary estimates: 2023 {_fmt(sens['year_2023'])}, 2024 {_fmt(sens['year_2024'])}, 2025 {_fmt(sens['year_2025'])}. Leave-one-year-out estimates are in sensitivity.json."]
 md+=['','## Linked 2023–2025 performance','', '| Policy | Gross % | Sharpe | Max DD % | Turnover |','|---|---:|---:|---:|---:|']
 for r in summary:
  mult=lambda k:None if r[k] is None else r[k]*100
  md.append(f"| {r['condition']} {r['arm']} {r['screen']} | {_fmt(mult('gross_return'),2)} | {_fmt(r['sharpe'])} | {_fmt(mult('max_drawdown'),2)} | {_fmt(r['turnover'],1)} |")
 recommendation=('The primary interaction interval is undefined; do not infer a regime model benefit from this study.' if first['estimate'] is None else 'The primary interaction is '+interpret+' with the interval shown above; this alone does not establish that a latent-state model will improve trading. Any later HMM study should be preregistered and evaluated separately.')
 md+=['','## Recommendation for a later HMM study','',recommendation]
 md+=['','The X2-F entries alias X1-F and are not independent accounts. Seed-level standard deviations and annual results are in the summary tables.','', '## Diagnostics and limits','','Figure sources and aggregate diagnostics are supplied with this report. Means of gate weights, expert correlations, scoring, fills, exit mechanisms and entry matches are in the nine aggregate diagnostic records. Gross midpoint fills and synthetic shorts do not establish executable net performance. L1 snapshots are not event-level order flow. Extra inputs also add parameters.','', 'The descriptive 2024–2025 slice, annual metrics, seed dispersion, all 44 contrasts and all 132 intervals are available in the tables directory. Gate, expert, scoring, trade and matching summaries are provided there as well.', '', '![Coverage](figures/coverage.pdf)','', '![Gate weights](figures/gating.pdf)','', '![Fills](figures/fills.pdf)','', '![Intervals](figures/intervals.pdf)','']
 note=None
 if (ROOT/'x0_amendment_seal.json').exists():
  from x0_adopt4a import verify_all_adoptions
  audit=verify_all_adoptions(ROOT)
  note=('Phase 4A restored the original batch order for X0. Expert and gate inference preceded timestamp selection. '
        'The first pilot attempt selected rows before expert inference, which changed the last digits of some gate inputs. '
        'For fold 1 and seed 42, the amended run reused '+str(audit['adopted'])+' verified selections and refitted the two affected X0 gates. '
        'The original pilot attempt contributed no performance observations.')
  md.extend(['','## X0 reproducibility amendment','',note])
 (ROOT/'review/REPORT.md').write_text('\n'.join(md),encoding='utf8')
 def texesc(s):return str(s).replace('_',r'\_')
 tex=[r'\section{Feature information and nonlinear routing}',r'This retrospective experiment evaluates a frozen calibrated breakout model and four directional-information conditions. The same eligible clock, 2023--2025 historical accounts, gross midpoint execution, and three paired seeds are used throughout.',f"The primary interaction on the 20\\% screen is {_fmt(first['estimate'])} with paired seven-day 95\\% interval [{_fmt(first['lower'])}, {_fmt(first['upper'])}]. The interpretation is {interpret}. The interval is pointwise and conditional on the trained paths.",r'\begin{longtable}{lrrrr}',r'\toprule Policy & Gross \% & Sharpe & Max DD \% & Turnover \\',r'\midrule\endhead']
 for r in summary:
  def percent(k):return None if r[k] is None else 100*r[k]
  tex.append(f"{texesc(r['condition']+' '+r['arm']+' '+r['screen'])} & {_fmt(percent('gross_return'),2)} & {_fmt(r['sharpe'])} & {_fmt(percent('max_drawdown'),2)} & {_fmt(r['turnover'],1)} \\\\")
 tex += [r'\bottomrule\end{longtable}',r'X2 fixed-weight forecasts and accounts alias X1 fixed-weight forecasts and are not independent observations. The standard deviation across seeds, annual results and descriptive 2024--2025 slice are supplied in the aggregate tables.',r'These results are exploratory; seed paths share dates and the reported intervals do not refit models or adjust for multiple comparisons. Turnover and exposure may explain performance differences.']
 if note:tex.extend([r'\paragraph{X0 reproducibility amendment.}',note])
 captions={'coverage':'Common eligible minute coverage','feature_drift':'Raw input median drift by year','support':'Purged directional-hit support','expert_correlation':'Expert probability correlations','gating':'Mean gate weights','disagreement':'Entry-time directional disagreement','calibration':'Directional reliability on the 20 percent screen','fills':'Annual fill frequency','exposure':'Annual exposure fraction','wealth':'Gross linked wealth by seed','drawdown':'Daily-close drawdown by seed','annual_metrics':'Annual Sharpe by condition','intervals':'Paired linked Sharpe contrasts on the 20 percent screen','diagram':'Experimental information flow','timeline':'Chronological fit, calibration and evaluation blocks'}
 for name,caption in captions.items():tex.append(r'\begin{figure}[p]\centering\includegraphics[width=.92\linewidth,height=.78\textheight,keepaspectratio]{figures/'+name+r'.pdf}\caption{'+caption+r'.}\end{figure}')
 (ROOT/'review/results_section.tex').write_text('\n'.join(tex)+'\n',encoding='utf8')
 standalone=r'''\documentclass{article}
\usepackage[margin=1in]{geometry}
\usepackage{booktabs,longtable,graphicx}
\begin{document}
\input{results_section.tex}
\end{document}
''';(ROOT/'review/standalone.tex').write_text(standalone,encoding='utf8')
 (ROOT/'review/feature_dictionary.md').write_text('# Frozen feature dictionary\n\n'+design['feature_dictionary']+'\n',encoding='utf8')
 (ROOT/'review/REPRODUCE.md').write_text('# Reproduction and limits\n\nFrom the run directory, use `bash phase4a_runner/launch.sh verify`, `report`, or `archive`. The compact archive contains the independent verifier and canonical daily matrices. Extract it into an isolated environment with Python, NumPy, SciPy, Matplotlib, PyTorch and a LaTeX installation, then run `offline_verify4a.py` in a separate network namespace with `PHASE4A_PARENT_NETNS` identifying the original namespace. The compact archive cannot reconstruct private L1 quotes, individual fills or checkpoints. All trading results are gross midpoint simulations.\n',encoding='utf8')
 (ROOT/'review/formula_registry.json').write_text(json.dumps({'primary':design['primary'],'contrasts':design['contrasts'],'execution':design['execution'],'optimisation':design['optimisation']},sort_keys=True,indent=2)+'\n')
 (ROOT/'review/environment.json').write_text(json.dumps({'design_sha256':sha(design_path),'versions':design['versions']},sort_keys=True,indent=2)+'\n')
 (ROOT/'review/count_ledger.json').write_text(json.dumps({'expected':design['expected'],'verified':{k:ev[k] for k in ('annual_canonical','linked_canonical','daily_canonical','contrasts','intervals')}},sort_keys=True,indent=2)+'\n')
 for _ in range(2):
  r=subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error','standalone.tex'],cwd=ROOT/'review',capture_output=True,text=True,timeout=180)
  if r.returncode:raise RuntimeError('LaTeX compilation failed: '+r.stdout[-3000:])
 log=(ROOT/'review/standalone.log').read_text(errors='replace')
 if 'LaTeX Warning: There were undefined references' in log or 'Overfull \\hbox' in log:raise ValueError('LaTeX references or layout require repair')
 files=['REPORT.md','results_section.tex','standalone.tex','standalone.pdf','REPRODUCE.md','feature_dictionary.md','formula_registry.json','environment.json','count_ledger.json','tables/linked_summary.csv','tables/annual_summary.csv','tables/slice_2024_2025_summary.csv']+['tables/'+name for name in diagnostic_tables]+['figures/'+name+'.pdf' for name in ('coverage','feature_drift','support','expert_correlation','gating','disagreement','calibration','fills','exposure','wealth','drawdown','annual_metrics','intervals','diagram','timeline')]
 result={'status':'pass_intermediate','files':{name:sha(ROOT/'review'/name) for name in files},'primary':first,'limitations':'Additional scientific, archive and publication verification required.'}
 atomic('report_intermediate.json',result);return result
