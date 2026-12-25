"""Build an additive thesis section from hash-verified Phase 5A aggregates."""
import hashlib,json,re,statistics,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];HERE=Path(__file__).resolve().parent

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(name):return json.loads((ROOT/name).read_text())
def esc(value):return value.replace("_", "\\_")
def main():
 report=read('REPORT_VERIFIED.json');design=sha(ROOT/'DESIGN_FROZEN.json')
 if report['status']!='pass' or report['design_sha256']!=design:raise ValueError('unverified report')
 for name in ('tables/intervals.json','tables/linked_metrics.json','tables/annual_metrics.json','tables/trade_summary.json','tables/states.json','tables/descriptive.json'):
  if sha(ROOT/'review'/name)!=report['files'][name]:raise ValueError('source changed '+name)
 forecast=read('forecast_addendum/VERIFIED.json')
 if forecast['status']!='pass_unique_forecast_addendum' or sha(ROOT/'forecast_addendum/unique_forecasts.json')!=forecast['output_sha256']:raise ValueError('unverified routing addendum')
 archive=read('forecast_addendum/review/ARCHIVE_VERIFIED.json');zpath=ROOT/'forecast_addendum/review/phase5a_regime_gate_review_small.zip'
 if sha(zpath)!=archive['sha256']:raise ValueError('review archive changed')
 with zipfile.ZipFile(zpath) as z:
  for n in ('score_addendum/predictive_addendum.tex','weight_addendum/state_weight_addendum.tex','forecast_addendum/routing_addendum.tex'):
   if hashlib.sha256(z.read(n)).hexdigest()!=sha(ROOT/n):raise ValueError('addendum differs from verified archive '+n)
 intervals=read('review/tables/intervals.json');linked=read('review/tables/linked_metrics.json');annual=read('review/tables/annual_metrics.json');trade=read('review/tables/trade_summary.json');states=read('review/tables/states.json');desc=read('review/tables/descriptive.json');routing=read('forecast_addendum/unique_forecasts.json')
 if len(intervals)!=30 or len(linked)!=12 or len(annual)!=12 or len(trade)!=108 or len(states)!=3:raise ValueError('unexpected source inventory')
 hit=[x for x in intervals if x['block_days']==7];assert len(hit)==10
 configs=[('X1','A'),('X1','N'),('X1H','A'),('X1H','N')]
 rows=[]
 for c,a in configs:
  v=[x for x in linked if x['condition']==c and x['arm']==a and x['group']=='all'];assert len(v)==1;v=v[0]
  rows.append(f"{c} & {a} & {v['gross_return']:.4f} & {v['sharpe']:.4f} & {v['max_drawdown']:.4f} & {v['turnover']:.1f} \\\\")
 metrics='\n'.join(rows)
 contrasts='\n'.join(f"{esc(x['contrast'])} & {x['estimate']:+.4f} & [{x['lower']:+.4f}, {x['upper']:+.4f}] & {x['valid']} \\\\" for x in hit)
 trade_rows=[]
 for c,a in configs:
  v=[x for x in trade if re.search(r'_'+c+'_'+a+r'_p20$',x['key'])];assert len(v)==27
  means=[statistics.mean(x['fills'] for x in v),statistics.mean(x['exit_counts']['hit'] for x in v),statistics.mean(x['exit_counts']['timeout'] for x in v),statistics.mean(x['blocked_nonzero_calls'] for x in v)]
  trade_rows.append(f"{c} & {a} & "+' & '.join(f'{x:.1f}' for x in means)+r' \\')
 trade_table='\n'.join(trade_rows)
 occupancy=[y['occupancy_share'] for f in states for b in f['blocks'] if b['block']=='E' for y in b['states']];assert len(occupancy)==18
 dh=next(x for x in hit if x['contrast']=='DH_all');inter=next(x for x in hit if x['contrast']=='I_all');t=routing['unique_package_totals'];loo=desc['leave_one_seed_out']['DH']['upstream']
 text=r'''\section{Causal regime context for frozen expert mixtures}
\subsection{Question and walk-forward design}
We ask whether causal latent-state context changes the relative performance of affine and nonlinear gates over four fixed directional experts. Three historical folds cover evaluation years 2023--2025. All 54 X1 price-only accounts are inherited; all 54 X1H gates are newly trained, including matching seeds. The three upstream seeds and three gate seeds are crossed within each fold. The breakout model, experts, historical support, execution policy and costs remain fixed. X1 uses 13 gate inputs, whereas X1H appends six probabilities, giving 19 inputs. These probabilities sum to one, so only five coordinates are independent. Shared dates recur across seed pairs; the 27 cells are not independent market histories.

Each six-state diagonal Gaussian HMM uses log volatility and signed ten-minute displacement. Per fold, three initializations are fit on A-fit alone, with the highest valid penalized likelihood selected under the frozen convergence rules. Parameters are then held fixed. The forward update is
\begin{equation}
 q_t(k)=\frac{p(x_t\mid k)\sum_j q_{t-1}(j)P_{jk}}{\sum_\ell p(x_t\mid \ell)\sum_j q_{t-1}(j)P_{j\ell}},
\end{equation}
using the initial distribution after a genuine gap. No smoothing or future observations enter a gate. State indices are fold-specific statistical labels, not common market regimes. Gate selection uses B-validation, and C calibrates scoring probabilities only. Evaluation trades use raw directional probabilities with the inherited p20 screen, zero transaction costs, midpoint execution and the original accounting rules.

\subsection{Trading results and inference}
Table~\ref{tab:synmetrics} reports means over nine linked seed pairs. Returns and drawdown are fractions; turnover is the sum of the registered annual turnover across linked years. The primary contrast is the nonlinear-minus-affine linked Sharpe gap under X1H. Its estimate is @DH@ with a paired seven-day block-bootstrap 95\% interval @CI@ (5,000 valid draws). The interaction, defined as the X1H gap minus the corresponding X1 gap, is @INTER@ with interval @ICI@. The interval includes zero; there is no clear evidence of a stable HMM interaction. The additive components matter: the HMM change in the nonlinear gate and the affine gate are reported separately in Table~\ref{tab:synci}.
\begin{table}[htbp]\centering\small\begin{tabular}{llrrrr}\hline
Condition & Gate & Return & Sharpe & Max drawdown & Turnover \\ \hline
@METRICS@
\hline\end{tabular}\caption{Mean linked-path outcomes across crossed seed pairs.}\label{tab:synmetrics}\end{table}
\begin{table}[htbp]\centering\small\begin{tabular}{lrrr}\hline
Contrast & Estimate & 95\% interval & Valid draws \\ \hline
@CONTRASTS@
\hline\end{tabular}\caption{Paired seven-day bootstrap comparisons. Off denotes off-diagonal seed pairs. Three- and fourteen-day sensitivity intervals are retained in the accompanying table.}\label{tab:synci}\end{table}
The leave-one-upstream-seed-out primary estimates range from @LOMIN@ to @LOMAX@; these are descriptive sensitivity checks, not independent replications. Annual results are retained in the accompanying table and should not be attributed causally to market regimes. In the 18 fold-specific E states, occupancy ranges from @OMIN@ to @OMAX@; E state labels cannot be compared directly across folds. The full state profiles, transition matrices, entropy and support flags accompany this section.

\subsection{Trade outcomes and limits}
Table~\ref{tab:syntrade} reports mean annual fill and exit counts over 27 annual accounts per configuration. Blocked calls occur when a nonzero model call cannot be executed under account state; they are not lost profits. The saved matching diagnostics distinguish common, unique and opposite-side fills and the other account's occupied or pending state. Entry and exit timing and timeout outcomes are path-dependent; trade-count differences alone do not measure gate skill.
\begin{table}[htbp]\centering\small\begin{tabular}{llrrrr}\hline
Condition & Gate & Fills & Barrier hits & Timeouts & Blocked calls \\ \hline
@TRADES@
\hline\end{tabular}\caption{Mean annual operational counts, across three folds and nine seed pairs.}\label{tab:syntrade}\end{table}

@PREDICTIVE@
@WEIGHTS@
@ROUTING@

\subsection{Interpretation}
The convex hull of the four frozen expert probabilities bounds the actions any simplex gate can induce. The predictive, allocation and routing summaries are descriptive and share market observations across seeds. HMM representation, memory and gate capacity change together, so the results do not isolate a causal regime effect. The exercise reuses a development history, overlapping labels and only three market years; all performance is gross of transaction costs and funding. These results do not establish deployment readiness. A defensible next study would test genuinely complementary experts with a matched baseline and a previously untouched evaluation period.
\clearpage
\begin{figure}[htbp]\centering\includegraphics[width=.85\linewidth]{../review/figures/intervals.pdf}\caption{Paired seven-day bootstrap intervals for registered contrasts.}\end{figure}
\begin{figure}[htbp]\centering\includegraphics[width=.85\linewidth]{../review/figures/matrix_DH.pdf}\caption{Primary nonlinear-minus-affine Sharpe gap across crossed seed pairs.}\end{figure}
\begin{figure}[htbp]\centering\includegraphics[width=.85\linewidth]{../review/figures/decision_reachability.pdf}\caption{Decision reachability under the fixed expert convex hull.}\end{figure}
\begin{figure}[htbp]\centering\includegraphics[width=.85\linewidth]{../review/figures/state_profiles_fold1.pdf}\caption{Illustrative fold-one statistical-state emission profiles; labels do not transfer across folds.}\end{figure}

'''
 def fmtinterval(x):return f"[{x['lower']:+.4f}, {x['upper']:+.4f}]"
 values={'@DH@':f"{dh['estimate']:+.4f}",'@CI@':fmtinterval(dh),'@INTER@':f"{inter['estimate']:+.4f}",'@ICI@':fmtinterval(inter),'@METRICS@':metrics,'@CONTRASTS@':contrasts,'@TRADES@':trade_table,'@LOMIN@':f'{min(loo.values()):+.4f}','@LOMAX@':f'{max(loo.values()):+.4f}','@OMIN@':f'{min(occupancy):.3f}','@OMAX@':f'{max(occupancy):.3f}','@PREDICTIVE@':(ROOT/'score_addendum/predictive_addendum.tex').read_text().replace(r'\section{',r'\subsection{'),'@WEIGHTS@':(ROOT/'weight_addendum/state_weight_addendum.tex').read_text().replace(r'\section{',r'\subsection{'),'@ROUTING@':(ROOT/'forecast_addendum/routing_addendum.tex').read_text().replace(r'\section{',r'\subsection{')}
 for k,v in values.items():text=text.replace(k,v)
 if '@' in text or t['reachable']!=91861:raise ValueError('unreplaced token or routing total')
 (HERE/'phase5a_synthesis.tex').write_text(text)
 wrapper=r'''\documentclass[11pt]{article}
\usepackage[margin=1in]{geometry}\usepackage{amsmath,graphicx,float,hyperref}
\begin{document}\input{phase5a_synthesis.tex}\end{document}
''';(HERE/'standalone.tex').write_text(wrapper)
 print(json.dumps({'status':'synthesis_sources_generated','design_sha256':design,'section_sha256':sha(HERE/'phase5a_synthesis.tex'),'intervals':len(hit),'trade_groups':len(trade_rows),'state_rows':len(occupancy),'source':'hash-verified aggregate tables'},sort_keys=True),flush=True)
if __name__=='__main__':main()
