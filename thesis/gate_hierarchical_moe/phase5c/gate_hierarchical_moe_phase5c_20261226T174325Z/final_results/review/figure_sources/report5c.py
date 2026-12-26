"""Produce thesis-ready aggregate Phase 5C reporting from committed evidence."""
import io,json,os,shutil,subprocess,tempfile
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import scope5c
import freeze5c,numerics5c,parent_audit5c as auth,parent_accounts5c,production5c,store5c
def unit(folder,kind,key,design):
 binding=json.loads((folder/'binding.json').read_text());v=store5c.verify(folder,kind,key,binding)
 if v is None or binding.get('design_sha256')!=design:raise ValueError('report dependency not committed')
 return v
def fmt(v):return 'undefined' if v is None else f'{v:.4f}'
def mean(v):return float(np.mean(v)) if all(x is not None for x in v) else None
def run(root,guard):
 root=Path(root).resolve(strict=True)
 if guard() is not True:raise RuntimeError('physical resource guard required')
 design=freeze5c.verify(root);config_sha=production5c.config(root,design);analysis=unit(root/'analysis/registered','phase5c_analysis','registered',design);diag=unit(root/'diagnostics/aggregate','phase5c_diagnostics','aggregate',design);score=json.loads((root/'receipts/SCORING_VERIFIED.json').read_text());cf=root/'numeric/canonical';cb=json.loads((cf/'binding.json').read_text());canonical=store5c.verify_arrays(cf,'phase5c_canonical','canonical',cb)
 if score.get('status')!='pass_post_lock_scoring' or canonical is None:raise ValueError('report evidence missing')
 review=root/'review';tables=review/'tables';fig=review/'figures';thesis=review/'thesis'
 for p in (tables,fig,thesis,review/'figure_sources'):p.mkdir(mode=0o700,parents=True,exist_ok=True)
 for name,value in (('annual',analysis['annual']),('linked',analysis['linked']),('intervals',analysis['intervals']),('diagnostics',diag),('scoring_summary',score['cells'])):store5c.put_once(tables/(name+'.json'),(json.dumps(value,sort_keys=True,allow_nan=False,indent=2)+'\n').encode())
 weights=[]
 for fold in (1,2,3):
  _,_,p=parent_accounts5c.unit(scope5c.parent(root)/'models'/f'fold{fold}'/'K6','allocator',f'fold{fold}_K6');weights.append(json.loads(p.read_text())['weights'])
 spec={'weights':weights,'policy_order':list(numerics5c.POLICIES),'substituted_expert':'E5','substitute_probability':.5,'cutoff':.2,'costs':0,'scope':'synthetic_only' if scope5c.fixture(root) else 'production'}
 if scope5c.fixture(root):spec['synthetic_expected_2025_hit_counts']=json.loads((root/'receipts/FIXTURE_INPUTS.json').read_text())['expected_2025_hit_counts']
 store5c.put_once(review/'CONTROL_SPEC.json',(json.dumps(spec,sort_keys=True,indent=2)+'\n').encode());store5c.put_once(review/'ALIAS_MAP.json',(json.dumps({'records':cb['records'],'scope':'authenticated annual identities and aliases; no private ledgers'},sort_keys=True,indent=2)+'\n').encode())
 store5c.put_once(review/'figure_sources/report5c.py',Path(__file__).read_bytes())
 os.environ.setdefault('MPLCONFIGDIR',str(root/'tmp/mpl'));import matplotlib
 matplotlib.use('Agg');matplotlib.rcParams.update({'font.size':9,'pdf.fonttype':42});import matplotlib.pyplot as plt
 def save(name):
  if guard() is not True:raise RuntimeError('lost resource guard')
  out=io.BytesIO();plt.tight_layout();plt.savefig(out,format='pdf',bbox_inches='tight',metadata={'Creator':'Phase 5C','CreationDate':datetime(2020,1,1,tzinfo=timezone.utc),'ModDate':datetime(2020,1,1,tzinfo=timezone.utc)});plt.close();store5c.put_once(fig/(name+'.pdf'),out.getvalue())
 d=canonical['daily'];dates=canonical['dates'];plt.figure(figsize=(8,3))
 for j,name in enumerate(numerics5c.POLICIES):plt.plot(dates[731:],np.cumprod(1+d[731:,:,j],axis=0).mean(axis=1),label=name)
 plt.ylabel('Mean marked gross wealth');plt.title('2025; zero transaction costs');plt.legend();save('wealth_2025')
 plt.figure(figsize=(7,2.8));ivs=[x for x in analysis['intervals'] if x['window']=='2025' and x['metric']=='sharpe' and x['block_days']==7]
 for j,x in enumerate(ivs):
  if x['estimate'] is not None:plt.plot(x['estimate'],j,'o',color='black')
  if x['lower'] is not None and x['upper'] is not None:plt.plot([x['lower'],x['upper']],[j,j],color='tab:blue')
 plt.axvline(0,color='grey');plt.yticks(range(3),[x['contrast'] for x in ivs]);plt.xlabel('Paired Sharpe difference; pointwise 95% interval');save('paired_intervals')
 plt.figure(figsize=(7,3));labels=['I','M','T'];x=np.arange(3);calls=[];fills=[]
 for name in labels:
  pairs=[c['pairs'][name] for c in diag['cells']];calls.append(sum(p['assumed_flat_calls']['left_only']+p['assumed_flat_calls']['right_only']+p['assumed_flat_calls']['opposite'] for p in pairs));fills.append(sum(p['left_only']+p['right_only']+p['simultaneous_opposite'] for p in pairs))
 plt.bar(x-.18,calls,.36,label='Different raw calls');plt.bar(x+.18,fills,.36,label='Unmatched or opposite fills');plt.xticks(x,labels);plt.ylabel('Count across three seeds');plt.legend();save('calls_and_fills')
 rows=[]
 for policy in numerics5c.POLICIES:
  cells=[v for v in analysis['annual'] if v['year']==2025 and v['policy']==policy];rows.append({'policy':policy,**{k:mean([v[k] for v in cells]) for k in ('gross_return','sharpe','max_drawdown','turnover')}})
 iv=lambda metric,name:next(v for v in ivs_all if (v['window'],v['metric'],v['contrast'],v['block_days'])==('2025',metric,name,7))
 ivs_all=analysis['intervals'];primary=iv('sharpe','I');lines=['# Phase 5C — E5 neutral-slot control','',f"Primary 2025 K6 minus K6N paired Sharpe difference: {fmt(primary['estimate'])}; seven-day 95% interval [{fmt(primary['lower'])}, {fmt(primary['upper'])}] ({primary['defined']}/5000 finite draws).",'', 'Retrospective gross midpoint execution, zero fees or funding. The three seeds share the same historical dates. This post hoc comparison concerns the frozen E5 vote at fixed weights; it does not establish tradability or the value of all L1 information.','', '| 2025 policy | Gross return | Sharpe | Fine-grid max drawdown | Turnover |','|---|---:|---:|---:|---:|']
 for r in rows:lines.append('| '+r['policy']+' | '+' | '.join(fmt(r[k]) for k in ('gross_return','sharpe','max_drawdown','turnover'))+' |')
 lines += ['', '## Registered 2025 comparisons','', '| Difference | Metric | Estimate | Lower 95% | Upper 95% | Defined |','|---|---|---:|---:|---:|---:|']
 for metric in ('sharpe','log_loss'):
  for name in ('I','M','T'):
   q=iv(metric,name);lines.append(f"| {name} | {metric} | {fmt(q['estimate'])} | {fmt(q['lower'])} | {fmt(q['upper'])} | {q['defined']}/5000 |")
 primary_loss=iv('log_loss','I');mechanical=iv('sharpe','M')
 if primary['lower'] is None or primary['upper'] is None:verdict='The primary trading interval is undefined.'
 elif primary['lower']<=0<=primary['upper']:verdict='The primary trading increment is unresolved because its interval includes zero; this does not establish equivalence.'
 elif primary['lower']>0:verdict='The primary interval is above zero for this retrospective gross comparison.'
 else:verdict='The primary interval is below zero for this retrospective gross comparison.'
 if primary['estimate'] is not None and primary_loss['estimate'] is not None:
  agreement='agree' if primary['estimate']*primary_loss['estimate']<0 else 'do not agree' if primary['estimate']*primary_loss['estimate']>0 else 'include a zero effect'
  verdict+=f" The economic and predictive point-estimate directions {agreement}, interpreting lower log loss as better."
 lines += ['', '## Interpretation','', verdict, f"The mechanical neutral-slot Sharpe difference is {fmt(mechanical['estimate'])}. Across seeds, the E5 vote changed {sum(c['changed_calls'] for c in diag['cells'])} screened raw calls; zero changed calls occurred when E5 was exactly neutral.", '', '## Monthly 2025 sensitivity','', '| Month | K6 − K6N gross return | K6 − K6N conditional log loss | K6 fills | K6N fills |', '|---|---:|---:|---:|---:|']
 for month in range(12):
  cells=[c['monthly'][month] for c in diag['cells']];gross=mean([c['policies']['K6']['gross_return']-c['policies']['K6N']['gross_return'] for c in cells]);loss=mean([None if c['policies']['K6']['conditional_log_loss'] is None or c['policies']['K6N']['conditional_log_loss'] is None else c['policies']['K6']['conditional_log_loss']-c['policies']['K6N']['conditional_log_loss'] for c in cells]);lines.append(f"| {cells[0]['month']} | {fmt(gross)} | {fmt(loss)} | {sum(c['policies']['K6']['fills'] for c in cells)} | {sum(c['policies']['K6N']['fills'] for c in cells)} |")
 lines += ['', 'I = K6 − K6N isolates the E5 vote; M = K6N − E1 is the mechanical neutral-slot effect; T = K6 − E1 is their sum. Positive log-loss differences are worse. Pointwise intervals are conditional on the fitted models.','', 'K6N retains the frozen E5 weight but substitutes 0.5 for its probability. In 2025 its effective E1 thresholds are approximately 0.5619012240 and 0.4380987760. The p20 screen, stateful midpoint execution, barrier, timeout and chronological guards are unchanged. Identical 2023 and 2024 K6N paths are authenticated aliases, not new replications.','', 'Detailed per-seed and annual metrics, all 36 intervals, monthly results, reliability bins, action cross-tabs and descriptive trade-matching totals are in the accompanying JSON tables. Trade log-wealth components are accounting descriptions, not an additive Sharpe or causal trade attribution. A single neural network versus a mixture remains untested.']
 store5c.put_once(review/'REPORT.md',('\n'.join(lines)+'\n').encode())
 tex=[r'\section{Fixed-weight order-book pressure and a neutral-slot control}',r'The frozen 2025 allocation assigns weights $w_1=0.8077384700378316$ and $w_5=0.19226152996216828$. The control retains all weights and replaces only the order-book expert probability by $0.5$: $p_{K6N}=\sum_{j\ne5}w_jp_j+0.5w_5$. All arms retain the p20 screen and the same stateful, zero-cost midpoint accounting. This retrospective comparison was specified after examining Phase 5B.',r'\begin{table}[htbp]\centering\small\begin{tabular}{lrrrr}\hline',r'Policy & Gross return & Sharpe & Max drawdown & Turnover \\ \hline']
 for r in rows:tex.append(r['policy']+' & '+' & '.join(fmt(r[k]) for k in ('gross_return','sharpe','max_drawdown','turnover'))+r' \\')
 tex += [r'\hline\end{tabular}\caption{Equally weighted means of the three 2025 seed paths.}\label{tab:phase5c_economic}\end{table}',f"The primary paired Sharpe contrast $K6-K6N$ is {fmt(primary['estimate'])}, with seven-day 95\\% interval [{fmt(primary['lower'])}, {fmt(primary['upper'])}]. The two supporting contrasts separate the neutral-slot effect and the total observed difference. The seeds share dates; intervals are pointwise and conditional on the frozen models.",r'\begin{figure}[htbp]\centering\includegraphics[width=.9\linewidth]{../figures/paired_intervals.pdf}\caption{2025 paired Sharpe contrasts with seven-day intervals.}\label{fig:phase5c_intervals}\end{figure}',r'This post hoc comparison does not establish after-cost profitability or resolve whether a single neural network can match a mixture.']
 store5c.put_once(thesis/'phase5c.tex',('\n'.join(tex)+'\n').encode());wrapper='\\documentclass{article}\n\\usepackage[margin=1in]{geometry}\n\\usepackage{graphicx}\n\\pdfinfoomitdate=1\n\\pdftrailerid{}\n\\begin{document}\n\\input{phase5c.tex}\n\\end{document}\n';store5c.put_once(thesis/'main.tex',wrapper.encode())
 with tempfile.TemporaryDirectory(prefix='phase5c-tex-',dir=root/'tmp') as td:
  td=Path(td);tt=td/'thesis';tt.mkdir();ff=td/'figures';ff.mkdir()
  for p in (thesis/'main.tex',thesis/'phase5c.tex'):shutil.copyfile(p,tt/p.name)
  for p in fig.glob('*.pdf'):shutil.copyfile(p,ff/p.name)
  proc=subprocess.run(['pdflatex','-no-shell-escape','-halt-on-error','-interaction=nonstopmode','main.tex'],cwd=tt,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
  if proc.returncode or 'Overfull \\hbox' in proc.stdout or 'Overfull \\vbox' in proc.stdout:raise RuntimeError('thesis compilation or layout failure: '+proc.stdout[-4000:])
  store5c.put_once(thesis/'phase5c.pdf',(tt/'main.pdf').read_bytes())
 files=sorted(p.relative_to(root).as_posix() for p in review.rglob('*') if p.is_file() and p!=review/'REPORT_MANIFEST.json');manifest={'status':'pass_report','design_sha256':design,'files':files,'sha256':{n:auth.sha(root/n) for n in files},'scope':'aggregate retrospective results; zero costs'};store5c.put_once(review/'REPORT_MANIFEST.json',store5c.encode(manifest));return manifest
