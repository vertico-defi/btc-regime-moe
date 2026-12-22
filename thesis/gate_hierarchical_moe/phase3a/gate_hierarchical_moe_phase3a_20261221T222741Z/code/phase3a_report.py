"""Generate Phase 3A thesis text from validated, committed aggregate results."""
from pathlib import Path
import json, math, hashlib
import numpy as np
import pandas as pd
P=Path(__file__).resolve().parent.parent
OUT=P/'review'
ARMS='A E1 E2 E3 E4 F K N S U'.split()
PAIRS='N-A N-F N-K N-S N-U N-E1 N-E2 N-E3 N-E4 A-K K-F'.split()

def fmt(x):
    if isinstance(x,(float,np.floating)): return f'{x:.5g}' if np.isfinite(x) else 'undefined'
    return str(x)
def tex(x):
    x=fmt(x)
    for a,b in [('\\',r'\textbackslash{}'),('_',r'\_'),('%',r'\%'),('&',r'\&'),('#',r'\#'),('−','-')]:x=x.replace(a,b)
    return x
def mdtable(df):
    cols=list(df.columns); out=['| '+' | '.join(cols)+' |','| '+' | '.join(['---']*len(cols))+' |']
    out += ['| '+' | '.join(fmt(x).replace('|',r'\|') for x in row)+' |' for row in df.itertuples(index=False,name=None)]
    return '\n'.join(out)
def table(title,frame,label):
    cols=list(frame.columns)
    lines=[r'\begin{table}[H]\centering\small',r'\caption{'+tex(title)+'}',r'\label{tab:phase3a-'+label+'}',r'\resizebox{\linewidth}{!}{\begin{tabular}{'+'l'*len(cols)+r'}\toprule', ' & '.join(map(tex,cols))+r'\\\midrule']
    lines += [' & '.join(map(tex,row))+r'\\' for row in frame.itertuples(index=False,name=None)]
    return '\n'.join(lines+[r'\bottomrule\end{tabular}}',r'\end{table}'])
def plot_equity(daily):
    lines=[]
    for arm in ARMS:
        paths=[]
        for seed in (42,43,44):
            v=daily[(daily.arm==arm)&(daily.seed==seed)].sort_values('day')
            if len(v)!=1096:raise ValueError('incomplete daily path: '+str((arm,seed)))
            paths.append(np.cumprod(1+v['return'].to_numpy()))
        v=np.mean(paths,axis=0); ii=np.unique(np.r_[np.arange(0,len(v),7),len(v)-1])
        lines.append(r'\addplot coordinates {'+' '.join(f'({i},{v[i]:.9g})' for i in ii)+r'};\addlegendentry{'+arm+'}')
    return '\n'.join([r'\begin{figure}[H]\centering',r'\begin{tikzpicture}\begin{axis}[width=.95\linewidth,height=6cm,xlabel={UTC day index},ylabel={gross linked wealth},legend columns=5,legend style={font=\tiny}]',*lines,r'\end{axis}\end{tikzpicture}',r'\caption{Linked gross wealth averaged across three independently compounded seed paths, weekly display points.}\label{fig:phase3a-equity}',r'\end{figure}'])
def plot_pairs(pair):
    lines=[]
    for i,name in enumerate(PAIRS):
        r=pair[(pair.contrast==name)&(pair.block_days==7)].iloc[0]
        if np.isfinite([r.estimate,r.lower,r.upper]).all():
            lines.append(r'\addplot+[only marks,mark=*,error bars/.cd,x dir=both,x explicit] coordinates {('+f'{r.estimate:.9g},{i}' + r') += ('+f'{r.upper-r.estimate:.9g},0'+r') -= ('+f'{r.estimate-r.lower:.9g},0'+r')};')
    return '\n'.join([r'\begin{figure}[H]\centering',r'\begin{tikzpicture}\begin{axis}[width=.9\linewidth,height=7cm,xlabel={paired Sharpe difference},ytick={0,...,10},yticklabels={'+','.join(PAIRS)+r'},y dir=reverse]',*lines,r'\end{axis}\end{tikzpicture}',r'\caption{Seven-day paired intervals, conditional on defined draws.}\label{fig:phase3a-intervals}',r'\end{figure}'])
def mechanism_plots(detail,diversity,routing,entry):
    yr=detail[(detail.contrast=='N-A') & (detail.seed=='mean') & detail.period.isin(['2023','2024','2025'])]
    yearcoords=' '.join(f'({r.period},{r.estimate:.8g})' for r in yr.itertuples() if np.isfinite(r.estimate))
    year=r"\begin{figure}[H]\centering\begin{tikzpicture}\begin{axis}[ybar,width=.8\linewidth,height=5cm,xtick={2023,2024,2025},xlabel={year},ylabel={N minus A Sharpe}]\addplot coordinates {"+yearcoords+r"};\end{axis}\end{tikzpicture}\caption{Annual primary contrast averaged after seed-specific calculation.}\label{fig:phase3a-years}\end{figure}"
    # Average the six pairs within each bank; do not align expert slots across banks.
    dv=diversity[diversity['subset'].eq('all')].copy() if 'subset' in diversity else diversity.copy()
    if {'side_disagreement','non_tie'}<=set(dv.columns):
        dv['disagreement_rate']=np.divide(dv.side_disagreement,dv.non_tie,out=np.full(len(dv),np.nan),where=dv.non_tie.to_numpy()!=0)
        column='disagreement_rate';ylabel='non-tie disagreement rate'
    else:
        column='mean_abs_difference';ylabel='mean absolute pair difference'
    dv=dv.groupby(['fold','seed'],as_index=False).mean(numeric_only=True)
    coords=' '.join(f'({i},{getattr(r,column):.8g})' for i,r in enumerate(dv.itertuples()) if np.isfinite(getattr(r,column)))
    diversityplot=r"\begin{figure}[H]\centering\begin{tikzpicture}\begin{axis}[ybar,width=.9\linewidth,height=5cm,xlabel={fold-seed bank index},ylabel={"+ylabel+r"}]\addplot coordinates {"+coords+r"};\end{axis}\end{tikzpicture}\caption{Forecast diversity, six pair means over all eligible E times within each fold-seed bank; undefined non-tie rates are omitted.}\label{fig:phase3a-diversity}\end{figure}"
    rt=(routing[routing['subset'].eq('all')] if 'subset' in routing else routing).groupby(['arm','fold','seed'],as_index=False).mean(numeric_only=True)
    rlines=[]
    for arm in ('K','A','N'):
        v=rt[rt.arm==arm].sort_values(['fold','seed']);co=' '.join(f'({i},{r.mean_effective_experts:.8g})' for i,r in enumerate(v.itertuples()))
        rlines.append(r'\addplot coordinates {'+co+r'};\addlegendentry{'+arm+'}')
    routeplot='\n'.join([r'\begin{figure}[H]\centering',r'\begin{tikzpicture}\begin{axis}[width=.9\linewidth,height=5cm,xlabel={fold-seed bank index},ylabel={effective experts},legend columns=3]',*rlines,r'\end{axis}\end{tikzpicture}',r'\caption{Effective expert counts for K, A and N.}\label{fig:phase3a-routing}',r'\end{figure}'])
    v=entry[entry.group==-1];el=[]
    for reason in ('hit','timeout','gap'):
        coords=[]
        for i,arm in enumerate(ARMS):
            value=v[v.arm==arm][reason+'_log_growth'].sum()/3
            coords.append(f'({i},{value:.8g})')
        el.append(r'\addplot coordinates {'+' '.join(coords)+r'};\addlegendentry{'+reason+'}')
    exits='\n'.join([r'\begin{figure}[H]\centering',r'\begin{tikzpicture}\begin{axis}[ybar,width=.95\linewidth,height=6cm,xlabel={arm},ylabel={mean linked log growth},xtick={0,...,9},xticklabels={'+','.join(ARMS)+r'},legend columns=3]',*el,r'\end{axis}\end{tikzpicture}',r'\caption{Signed log growth by exit reason, summed across years then averaged across seeds.}\label{fig:phase3a-exits}',r'\end{figure}'])
    return year,diversityplot,routeplot,exits

def write():
    checks=json.loads((OUT/'EVALUATION_COMMIT.json').read_text())
    if checks.get('status')!='pass' or any(checks.get(k)!=v for k,v in [('annual_accounts',90),('linked_accounts',30),('daily_rows',32880)]): raise ValueError('evaluation completeness checks failed')
    for name,digest in checks.get('sha256',{}).items():
        if hashlib.sha256((OUT/name).read_bytes()).hexdigest()!=digest:raise ValueError('evaluation output digest mismatch: '+name)
    if not checks.get('sha256'):raise ValueError('evaluation receipt has no output digests')
    annual=pd.read_csv(OUT/'annual_metrics.csv'); linked=pd.read_csv(OUT/'linked_metrics.csv'); means=pd.read_csv(OUT/'linked_means.csv'); pair=pd.read_csv(OUT/'paired.csv'); detail=pd.read_csv(OUT/'paired_seed_year.csv',dtype={'seed':str,'period':str}); daily=pd.read_csv(OUT/'daily_returns.csv.gz')
    if (len(annual),len(linked),len(daily),len(pair))!=(90,30,32880,33):raise ValueError('invalid output counts')
    if set(means.arm)!=set(ARMS) or len(means)!=10:raise ValueError('missing or duplicate means')
    cols=['arm','gross_return','sharpe','max_drawdown_fine','max_drawdown_daily','turnover']
    metrics=means.set_index('arm').loc[ARMS].reset_index()[cols]
    pairs=pair.set_index(['contrast','block_days']).loc[[(p,w) for p in PAIRS for w in (7,3,14)]].reset_index()
    years=detail[detail.contrast.eq('N-A')].copy()
    pr=pair[(pair.contrast=='N-A')&(pair.block_days==7)].iloc[0]
    conclusion=('undefined because one or more seed Sharpes are undefined' if not np.isfinite([pr.lower,pr.upper]).all() else 'inconclusive because the interval spans zero' if pr.lower<=0<=pr.upper else 'does not span zero; this is exploratory and unadjusted')
    description=('This retrospective, gross-of-costs BTC/USDT development study uses chronological 2023–2025 evaluation with all idle days included. Four unrestricted 89-parameter directional experts share an input design but have independent starts and training orders. A 24-parameter affine gate and an 84-parameter nonlinear gate pool their fixed probabilities; a 441-parameter single network is a capacity comparator. U is the frozen Phase 2 logistic control. All seeds share the same historical market path.')
    method=('Experts and S minimise conditional binary log loss on A-fit observed hits and are selected on A-validation. Allocators are trained on the frozen expert forecasts on B-fit and selected on B-validation. K is a constrained constant simplex mixture and F is uniform. Given breakout probability b, raw conditional p and mixture weights w, p=sum(w_j p_j), and the three-outcome probabilities are (bp,b(1-p),1-b). C is used solely for diagnostic calibration; raw direction and the common frozen breakout score drive the trading policy. Entries use the prescribed 0.45/0.55 directional thresholds and fold-specific breakout cutoffs; exits use barrier, expiry and recovery rules. The period is repeatedly examined development data, not untouched confirmation.')
    limits=('Sharpe is annualised using daily simple returns with sample standard deviation; gross return and drawdowns are not annualised. Fine drawdown uses the marked path. The eleven prespecified contrasts use common-date non-wrapping moving blocks independently within years, 5,000 draws and three widths; intervals are pointwise, unadjusted and conditional on defined draws. Fit uncertainty, fees, spread, slippage, live fills and independent market histories are not represented. A difference from F alone does not establish a nonlinear advantage over A. S also differs in training chronology. Expert identities do not align across independently fitted banks.')
    diagnostics=[]
    for file,title in [('historical_controls.csv','Historical Phase 2 T/M controls'),('U_reproduction.csv','U control reproduction'),('diversity.csv','Forecast diversity'),('routing.csv','Router weights and utilisation'),('influence.csv','Forecast and decision influence'),('context.csv','Market context'),('forecast_scores.csv','Predictive scores'),('match_summary.csv','Matched trades'),('entry_groups.csv','Entry funnel and exit contributions')]:
        frame=pd.read_csv(OUT/file)
        if frame.empty: raise ValueError('empty diagnostic '+file)
        diagnostics.append((title,file,frame))
    msg=f'The primary N minus A estimate is {fmt(pr.estimate)}, with seven-day 95% interval [{fmt(pr.lower)}, {fmt(pr.upper)}]; {int(pr.valid_draws)} draws were defined and {int(pr.undefined_draws)} were undefined. The result is {conclusion}.'
    lines=['# Phase 3A: four-expert dense routing','',description,'','## Method and execution','',method,'','## Linked financial metrics','',mdtable(metrics),'','## Paired linked Sharpe contrasts','',mdtable(pairs),'','## Primary contrast by year, seed and omitted year','',mdtable(years),'',msg,'','## Mechanism and attribution','']
    for title,file,frame in diagnostics:
        lines.extend(['### '+title,'',f'Full fold- and seed-keyed observations: `{file}` ({len(frame)} aggregate rows).','',mdtable(frame.head(12)),''])
    lines += ['Exit contributions are additive in log growth, not Sharpe. Forecast scores do not imply execution or fills. See the accompanying complete tables for all fold and seed strata.','', '## Limitations and next step','',limits,'', 'Assess bank diversity and the N versus A comparison together before deciding whether a later sparse-routing test is warranted. No subsequent experiment is launched here.','']
    (OUT/'REPORT.md').write_text('\n'.join(lines))
    tx=[r'\section{Four-expert dense routing}\label{sec:phase3a}',tex(description),r'\subsection{Design and execution}',tex(method),r'\[p=\sum_{j=1}^{4}w_jp_j,\qquad (P_U,P_D,P_0)=(bp,b(1-p),1-b).\]',r'\subsection{Financial accounts}',table('Linked metrics averaged across seeds.',metrics,'metrics'),plot_equity(daily),r'\subsection{Paired inference}',table('Paired Sharpe estimates and interval sensitivities.',pairs,'paired'),plot_pairs(pair),tex(msg),table('Primary contrast by year, seed and omitted year.',years,'years'),r'\subsection{Mechanisms and trade attribution}']
    for title,file,frame in diagnostics:
        tx += [r'\subsubsection{'+tex(title)+'}',tex('The complete fold and seed keyed aggregate table accompanies this report.'),table(title+'; first aggregate rows, full table supplied separately.',frame.head(8),file.replace('.csv',''))]
    tx.extend(mechanism_plots(detail,pd.read_csv(OUT/'diversity.csv'),pd.read_csv(OUT/'routing.csv'),pd.read_csv(OUT/'entry_groups.csv')))
    tx += [r'\subsection{Limitations and interpretation}',tex(limits),tex('Assess bank diversity and the N versus A comparison together before deciding whether a later sparse-routing test is warranted.')]
    (OUT/'results_section.tex').write_text('\n\n'.join(tx)+'\n')
    (OUT/'standalone.tex').write_text('\\documentclass{article}\n\\usepackage{amsmath,booktabs,graphicx,float,pgfplots}\n\\pgfplotsset{compat=1.18}\n\\begin{document}\n\\input{results_section.tex}\n\\end{document}\n')
    return {'status':'pass','report':str(OUT/'REPORT.md')}
if __name__=='__main__':write()

def fixture(outdir):
    """Exercise the real report writer only in a separate fixture workspace."""
    global OUT
    root=Path(outdir).resolve(); real=P.resolve()
    if root==real or real in root.parents or root in real.parents:
        raise ValueError('fixture root must be separate from experiment tree')
    old=OUT
    try:
        OUT=root/'review'
        return write()
    finally:OUT=old
