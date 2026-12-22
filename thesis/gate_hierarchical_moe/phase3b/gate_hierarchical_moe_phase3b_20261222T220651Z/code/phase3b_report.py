"""Thesis-oriented report and private vector figures from verified aggregates."""
from pathlib import Path
import json,os
os.environ.setdefault('MPLCONFIGDIR','/tmp/phase3b-matplotlib')
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from phase3b_registry import ARMS,CONTRASTS,TASKS
P=Path(__file__).resolve().parent.parent;OUT=P/'review';FIG=OUT/'figures'

def fmt(x):
 if isinstance(x,(float,np.floating)):return f'{x:.5g}' if np.isfinite(x) else 'undefined'
 return str(x)
def tex(x):
 s=fmt(x)
 for a,b in [('\\',r'\textbackslash{}'),('_',r'\_'),('%',r'\%'),('&',r'\&'),('#',r'\#'),('−','-')]:s=s.replace(a,b)
 return s
def mdtable(df):
 cols=list(df.columns);rows=['| '+' | '.join(cols)+' |','| '+' | '.join(['---']*len(cols))+' |']
 rows.extend('| '+' | '.join(fmt(v).replace('|',r'\|') for v in x)+' |' for x in df.itertuples(index=False,name=None));return '\n'.join(rows)
def table(title,frame,label):
 if len(frame)>18:return '\n'.join(table(title+f' (part {i//18+1})',frame.iloc[i:i+18],label+f'-{i//18+1}') for i in range(0,len(frame),18))
 cols=list(frame.columns);lines=[r'\begin{table}[H]\centering\small',r'\caption{'+tex(title)+'}',r'\label{p3b:tab:'+label+'}',r'\resizebox{\linewidth}{!}{\begin{tabular}{'+'l'*len(cols)+r'}\toprule',' & '.join(map(tex,cols))+r'\\\midrule']
 lines.extend(' & '.join(map(tex,row))+r'\\' for row in frame.itertuples(index=False,name=None));return '\n'.join(lines+[r'\bottomrule\end{tabular}}',r'\end{table}'])
def figref(name,caption):
 return '\n'.join([r'\begin{figure}[H]\centering',r'\IfFileExists{figures/'+name+r'.pdf}{\includegraphics[width=.9\linewidth]{figures/'+name+r'.pdf}}{\fbox{Private figure not included in this export.}}',r'\caption{'+tex(caption)+'}',r'\label{p3b:fig:'+name+r'}',r'\end{figure}'])
def save(fig,name):
 fig.tight_layout();fig.savefig(FIG/(name+'.pdf'),bbox_inches='tight');plt.close(fig)

def figures(daily,paired,learning,diversity,routing,reliability,entry,matching):
 FIG.mkdir(parents=True,exist_ok=True);chosen=('Nj','Aj','Nf','Af','Ff','Fj','Sj','Sf','U');fig,ax=plt.subplots(figsize=(8,4.2))
 for arm in chosen:
  vals=[]
  for seed in (42,43,44):
   x=daily[(daily.arm==arm)&(daily.seed==seed)].sort_values('day')['return'].to_numpy();assert len(x)==1096;vals.append(np.cumprod(1+x))
  ax.plot(np.mean(vals,axis=0),label=arm,linewidth=1)
 ax.set(xlabel='UTC day index',ylabel='Mean linked gross wealth');ax.legend(ncol=5,fontsize=7);save(fig,'equity')
 fig,ax=plt.subplots(figsize=(8,4.2))
 for arm in ('Nj','Aj','Nf','Af','Sj','U'):
  vals=[]
  for seed in (42,43,44):
   x=daily[(daily.arm==arm)&(daily.seed==seed)].sort_values('day')['return'].to_numpy();wealth=np.r_[1.,np.cumprod(1+x)];vals.append((1-wealth/np.maximum.accumulate(wealth))[1:])
  ax.plot(np.mean(vals,axis=0),label=arm,linewidth=1)
 ax.set(xlabel='UTC day index',ylabel='Mean seed daily drawdown');ax.legend(ncol=3,fontsize=7);save(fig,'drawdown')
 p=paired[paired.block_days==7].set_index('contrast').loc[list(CONTRASTS)].reset_index();fig,ax=plt.subplots(figsize=(7,5))
 for i,row in p.iterrows():
  if np.isfinite([row.estimate,row.lower,row.upper]).all():ax.hlines(i,row.lower,row.upper,color='C3' if row.contrast=='C01' else 'C0');ax.plot(row.estimate,i,'o',color='C3' if row.contrast=='C01' else 'C0')
 ax.axvline(0,color='black',linewidth=.7);ax.set(yticks=range(len(p)),yticklabels=p.contrast,xlabel='Paired linked Sharpe contrast');ax.invert_yaxis();save(fig,'paired')
 fig,ax=plt.subplots(figsize=(7,3.8));counts=[int(((learning.arm==a)&(learning.best_epoch==0)).sum()) for a in TASKS];ax.bar(TASKS,counts);ax.set(xlabel='Optimisation arm',ylabel='Epoch-zero selections (of 9)',ylim=(0,9));save(fig,'selection')
 hist=[]
 for fold in (1,2,3):
  for seed in (42,43,44):
   for arm in TASKS:
    m=json.loads((P/f'fits/fold{fold}_seed{seed}/{arm}/COMMIT.json').read_text())
    hist.extend(dict(fold=fold,seed=seed,arm=arm,**row) for row in m['history'])
 h=pd.DataFrame(hist);h.drop(columns=['gradient_norms']).to_csv(OUT/'learning_histories.csv.gz',index=False,compression='gzip',float_format='%.17g');h.groupby(['arm','epoch']).agg(support=('validation_loss','count'),mean_validation_loss=('validation_loss','mean'),mean_training_loss=('train_loss','mean')).reset_index().to_csv(OUT/'learning_history_summary.csv',index=False,float_format='%.17g')
 fig,ax=plt.subplots(figsize=(7,3.8))
 for arm in TASKS:
  q=h[h.arm==arm].groupby('epoch').validation_loss.mean();ax.plot(q.index,q.values,label=arm,linewidth=1)
 ax.set(xlabel='Epoch',ylabel='Mean available B-validation loss');ax.legend(ncol=3,fontsize=7);save(fig,'loss_history')
 q=diversity[diversity['subset'].isin(['eligible','B_validation'])].groupby(['bank','subset']).mean_abs_difference.mean().unstack();q.plot.bar(figsize=(7,3.8));plt.ylabel('Mean pairwise absolute difference');save(plt.gcf(),'diversity')
 q=routing[routing['subset']=='eligible'].drop_duplicates(['fold','seed','arm']).groupby('arm').mean_effective_experts.mean().reindex(['Af','Nf','Aj','Nj']);fig,ax=plt.subplots(figsize=(6,3.8));q.plot.bar(ax=ax);ax.set(ylabel='Mean effective expert count',ylim=(0,4));save(fig,'routing')
 q=reliability[(reliability.kind=='direction')&(reliability['mode']=='raw')&(reliability['subset']=='all')];fig,ax=plt.subplots(figsize=(5,4))
 for arm in ('Nj','Aj','Nf','Ff','Sj','U'):
  z=q[q.arm==arm].copy();z['pweight']=z.mean_probability*z['count'];z['oweight']=z.observed_fraction*z['count'];g=z.groupby('bin')[['pweight','oweight','count']].sum();g=g[g['count']>0];ax.plot(g.pweight/g['count'],g.oweight/g['count'],marker='o',label=arm,linewidth=1)
 ax.plot([0,1],[0,1],color='black',linewidth=.7);ax.set(xlabel='Predicted conditional upper probability',ylabel='Observed upper fraction');ax.legend(fontsize=6);save(fig,'calibration')
 q=entry[entry.group==-1].groupby('arm')[[x+'_log_growth' for x in ('hit','timeout','gap')]].sum().reindex(ARMS)/3;q.plot.bar(figsize=(8,4));plt.ylabel('Mean linked additive log growth');save(plt.gcf(),'exits')
 q=matching.groupby('contrast')[['common','left_only','right_only']].sum();q.plot.bar(figsize=(8,4));plt.ylabel('Matched fill counts across nine cells');save(plt.gcf(),'matching')
 return h

def write():
 checks=json.loads((OUT/'EVALUATION_COMMIT.json').read_text())
 if checks.get('status')!='pass' or any(checks.get(k)!=v for k,v in [('annual_accounts',81),('linked_accounts',27),('daily_rows',29592),('paired_rows',39)]):raise ValueError('evaluation completeness checks failed')
 annual=pd.read_csv(OUT/'annual_metrics.csv');linked=pd.read_csv(OUT/'linked_metrics.csv');means=pd.read_csv(OUT/'linked_means.csv');pair=pd.read_csv(OUT/'paired.csv');detail=pd.read_csv(OUT/'paired_seed_year.csv',dtype={'seed':str,'period':str});daily=pd.read_csv(OUT/'daily_returns.csv.gz');learning=pd.read_csv(OUT/'learning.csv');div=pd.read_csv(OUT/'diversity.csv');router=pd.read_csv(OUT/'routing.csv');reliability=pd.read_csv(OUT/'reliability.csv');entry=pd.read_csv(OUT/'entry_groups.csv');matching=pd.read_csv(OUT/'match_summary.csv')
 if (len(annual),len(linked),len(daily),len(pair),len(learning))!=(81,27,29592,39,54) or set(means.arm)!=set(ARMS) or len(means)!=9:raise ValueError('invalid report input counts')
 metrics=means.set_index('arm').loc[list(ARMS)].reset_index()[['arm','gross_return','sharpe','max_drawdown_fine','max_drawdown_daily','turnover']];pairs=pair.set_index(['contrast','block_days']).loc[[(c,w) for c in CONTRASTS for w in (7,3,14)]].reset_index();primary=pairs[(pairs.contrast=='C01')&(pairs.block_days==7)].iloc[0];interpretation='undefined' if not np.isfinite([primary.lower,primary.upper]).all() else 'inconclusive because the interval includes zero' if primary.lower<=0<=primary.upper else 'exploratory evidence away from zero'
 desc='This retrospective BTC/USDT development study evaluates gross performance from 2023 to 2025. Four independently fitted Phase 3A experts and a single-network comparator are inherited unchanged at initialization. Af and Nf train only new affine or neural gates; Fj, Aj and Nj jointly update cloned experts with fixed, affine or nonlinear allocation. Sj continues the cloned single network. The breakout model, execution policy and U control remain fixed.'
 method='The six optimization tasks per fold and seed use B-fit observed first-hit labels, B-validation selection including the exact epoch-zero state, matched deterministic permutations and fresh Adam optimizers. The conditional mixture loss is the negative log of the weighted mean expert likelihood, with live expert gradients in joint arms. C calibration is scoring only. Raw conditional probabilities and the inherited breakout score drive the policy. Years are linked within seed before three paired seed-level contrasts are averaged.'
 limits='Sharpe uses daily simple returns with sample standard deviation. Fine drawdown uses the marked path; gross return and drawdown are not annualized. Non-wrapping moving blocks use the same dates for every arm and seed, 5,000 draws and three widths. Intervals are pointwise and unadjusted, conditional on fixed fits and one shared market history. Trading fees, spread, slippage, fit uncertainty and untouched confirmation are not represented. Joint-system differences do not isolate a pure gate effect.'
 figures(daily,pair,learning,div,router,reliability,entry,matching)
 primarytext=f"The primary C01 estimate is {fmt(primary.estimate)}, with seven-day 95% interval [{fmt(primary.lower)}, {fmt(primary.upper)}]; {int(primary.valid_draws)} draws were defined and {int(primary.undefined_draws)} were undefined. The result is {interpretation}."
 selected=detail[detail.contrast.isin(['C01','C02','C03','C08','C10'])].copy();sensitivity=pd.read_csv(OUT/'omission_sensitivities.csv');q3=sensitivity[(sensitivity.kind=='quarter_direct')&(sensitivity.omitted=='2024-Q3')][['contrast','estimate']]
 if len(q3)!=5:raise ValueError('Q3 2024 sensitivity missing')
 zero=learning.groupby('arm',as_index=False).agg(epoch_zero_wins=('epoch_zero_won','sum'),cap_hits=('cap_hit','sum'),mean_best_epoch=('best_epoch','mean'))
 sections=[]
 for name,title in [('historical_controls.csv','Historical controls'),('bank_loss.csv','Expert directional loss'),('diversity.csv','Expert diversity'),('routing.csv','Router utilization'),('influence.csv','Probability changes'),('context.csv','Market context'),('forecast_scores.csv','Predictive scores'),('match_summary.csv','Trade matching'),('entry_groups.csv','Entry and exit attribution')]:
  df=pd.read_csv(OUT/name)
  if df.empty:raise ValueError('empty diagnostic '+name)
  sections.append((title,name,df))
 advice='Prioritize independent confirmation and transaction-cost sensitivity before changing the routing architecture.' if interpretation!='inconclusive because the interval includes zero' else 'Investigate expert differentiation and cost sensitivity before claiming an incremental nonlinear-gate advantage.'
 text=['# Phase 3B: joint four-expert directional learning','',desc,'','## Design and execution','',method,'','## Linked financial metrics','',mdtable(metrics),'','## Paired contrasts','',mdtable(pairs),'','## Year and seed sensitivity','',mdtable(selected),'','## Q3 2024 omission','',mdtable(q3),'','## Selection','',mdtable(zero),'',primarytext,'','## Mechanism and attribution','']
 for title,name,df in sections:text+=['### '+title,'',f'Full fold- and seed-keyed aggregate table: `{name}` ({len(df)} rows).','',mdtable(df.head(8)),'']
 text+=['## Limitations and next step','',limits,'',advice,''];(OUT/'REPORT.md').write_text('\n'.join(text))
 tx=[r'\section{Joint four-expert directional learning}\label{p3b:section}',tex(desc),r'\subsection{Design and execution}',tex(method),r'\[p_i=\sum_{j=1}^{4}w_{ij}\sigma(z_{ij}),\qquad q_i=(b_ip_i,b_i(1-p_i),1-b_i).\]',r'\[L=-n^{-1}\sum_i\log\sum_j w_{ij}\sigma((2u_i-1)z_{ij}).\]',table('Nine-arm linked metrics averaged across paired seeds.',metrics,'metrics'),figref('equity','Mean of independently linked seed equity levels.'),figref('drawdown','Mean of per-seed daily drawdown paths.'),r'\subsection{Paired inference}',table('Predeclared paired contrasts and block-width sensitivity.',pairs,'contrasts'),figref('paired','Seven-day paired intervals; C01 is primary.'),tex(primarytext),table('Year, seed and omitted-year sensitivities.',selected,'sensitivity'),table('Contrasts excluding Q3 2024.',q3,'q3'),r'\subsection{Learning and mechanisms}',table('Epoch-zero and cap counts across nine tasks.',zero,'selection')]
 for name,title in [('selection','Epoch-zero selections.'),('loss_history','Available-seed mean validation loss by epoch; late epochs have fewer contributors.'),('diversity','Within-bank probability diversity.'),('routing','Effective expert utilization.'),('calibration','Conditional direction reliability.'),('matching','Matched and unique fill counts.'),('exits','Additive log-growth contributions by exit type.')]:tx.append(figref(name,title))
 for title,name,df in sections:tx += [r'\subsubsection{'+tex(title)+'}',tex('The complete aggregate table is supplied separately.'),table(title+'; selected columns, full table supplied separately.',df.head(6).iloc[:,:9],name.replace('.csv','').replace('_','-'))]
 tx += [r'\subsection{Limitations and recommendation}',tex(limits),tex(advice)]
 (OUT/'results_section.tex').write_text('\n\n'.join(tx)+'\n');(OUT/'standalone.tex').write_text('\\documentclass{article}\n\\usepackage{amsmath,booktabs,graphicx,float}\n\\begin{document}\n\\input{results_section.tex}\n\\end{document}\n');return {'status':'pass','report':str(OUT/'REPORT.md')}
if __name__=='__main__':write()
