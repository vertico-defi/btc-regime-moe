"""Generate the versioned additive annual-return correction and thesis table."""
import csv,hashlib,json,re,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
from worker5a import Context
ctx=Context();v=json.loads((HERE/'NUMERICAL_VERIFIED.json').read_text());rows=v['corrected_annual']
if v['status']!='pass_independent_numerical_reconciliation' or len(rows)!=12:raise ValueError('numerical verification required')
expected={(y,c,a) for y in (2023,2024,2025) for c in ('X1','X1H') for a in ('A','N')}
if {(x['year'],x['condition'],x['arm']) for x in rows}!=expected:raise ValueError('annual keys')
rows.sort(key=lambda x:(x['year'],('X1','X1H').index(x['condition']),('A','N').index(x['arm'])))
changes=[]
for year in (2023,2024,2025):
 for condition in ('X1','X1H'):
  a=next(x for x in rows if (x['year'],x['condition'],x['arm'])==(year,condition,'A'));n=next(x for x in rows if (x['year'],x['condition'],x['arm'])==(year,condition,'N'))
  old='A' if a['published_gross_return']>n['published_gross_return'] else 'N';new='A' if a['gross_return']>n['gross_return'] else 'N'
  if old!=new:changes.append({'year':year,'condition':condition,'published_higher':old,'corrected_higher':new})
for year,condition in ((2023,'X1H'),(2024,'X1H')):
 if not any(x['year']==year and x['condition']==condition for x in changes):
  # The 2023 requirement is a sign change, not necessarily a within-condition ranking reversal.
  if (year,condition)!=(2023,'X1H'):raise ValueError('expected ranking change missing')
file=HERE/'annual_corrected.json';file.write_text(json.dumps({'schema':'phase5a-annual-correction-v1','rows':rows,'ranking_changes':changes,'source_verification_sha256':hashlib.sha256((HERE/'NUMERICAL_VERIFIED.json').read_bytes()).hexdigest()},sort_keys=True,indent=2)+'\n')
fields=('year','condition','arm','published_gross_return','gross_return','delta_percentage_points','sharpe','max_drawdown','turnover')
with (HERE/'annual_corrected.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
md=['# Phase 5A annual return correction','','The published annual gross returns used the gate-seed axis as a condition index and mixed arms. All 12 published annual gross-return means are superseded by this table. Returns are compounded separately for each seed pair and then averaged over nine pairs. Sharpe, maximum drawdown and turnover are unchanged.','','| Year | Model | Gate | Published | Corrected | Change (percentage points) | Sharpe | Max DD | Turnover |','|---:|---|---|---:|---:|---:|---:|---:|---:|']
for x in rows:md.append(f"| {x['year']} | {x['condition']} | {x['arm']} | {100*x['published_gross_return']:+.4f}% | {100*x['gross_return']:+.4f}% | {x['delta_percentage_points']:+.4f} | {x['sharpe']:.4f} | {100*x['max_drawdown']:.2f}% | {x['turnover']:.1f} |")
md+=['','2023 X1H N changes from a negative to a positive gross annual return. Within X1H in 2024, A overtakes N; other within-condition ranking reversals are listed in `annual_corrected.json`. Annual rankings do not establish treatment effects.','','The linked metrics and all 30 registered bootstrap intervals are unchanged: the primary DH_all is −0.0630900411 with seven-day 95% interval [−0.2139026190, +0.0696525112]. The interaction is +0.06992957 with interval [−0.04151824, +0.18754282]. These are retrospective, gross results conditional on fitted models.','','Superseded fields: `review/tables/annual_metrics.json` gross_return for all 12 rows; the annual sensitivity table in `handoff/RESULTS.md`; the corresponding published `final_results/review/tables/annual_metrics.json` and `results_handoff/RESULTS.md`. The original reports and ZIPs remain historical evidence. The `annual_risk` figure uses drawdown and is unaffected. The synthesis main table uses linked metrics and is unaffected; its annual-table reference should use this correction.','','The original `bash phase5a_runner/launch.sh inspect ...` remains unavailable. The supported amended command is `bash inspection/inspect.sh --fold 1 --bank-seed 42 --gate-seed 43 --condition X1H --arm N --event entry --last 10`. Individual decision traces remain private.']
(HERE/'CORRECTION.md').write_text('\n'.join(md)+'\n')
tex=[r'\section{Correction to Phase 5A annual gross returns}',r'The original annual gross-return summary mixed a seed axis with condition and arm axes. Each corrected entry compounds daily returns within each of the nine seed pairs before averaging. Annual Sharpe, fine-grid drawdown, turnover, linked results and all registered intervals are unchanged.',r'\begin{table}[htbp]\centering\small\resizebox{\linewidth}{!}{\begin{tabular}{rllrrrrrr}\hline',r'Year & Model & Gate & Published & Corrected & $\Delta$ (pp) & Sharpe & Max DD & Turnover \\ \hline']
for x in rows:tex.append(f"{x['year']} & {x['condition']} & {x['arm']} & {100*x['published_gross_return']:+.4f}\\% & {100*x['gross_return']:+.4f}\\% & {x['delta_percentage_points']:+.4f} & {x['sharpe']:.4f} & {100*x['max_drawdown']:.2f}\\% & {x['turnover']:.1f} "+r'\\')
tex += [r'\hline\end{tabular}}\caption{Corrected annual gross returns. Changes are percentage points; results are gross and retrospective.}\end{table}',r'In 2023 the X1H nonlinear annual return changes sign; in 2024 X1H affine exceeds X1H nonlinear. These annual differences do not establish a treatment effect. The primary seven-day linked Sharpe contrast remains $-0.0631$ with 95\% interval $[-0.2139,0.0697]$.',r'The original Phase 5A synthesis main table reports linked quantities and is unchanged. References to its annual sensitivity table should use this corrected table.']
(HERE/'annual_correction.tex').write_text('\n'.join(tex)+'\n');(HERE/'standalone.tex').write_text('\\documentclass{article}\n\\usepackage[margin=1in]{geometry}\n\\usepackage{graphicx}\n\\begin{document}\n\\input{annual_correction.tex}\n\\end{document}\n')
for _ in range(2):
 if not ctx.guard():raise RuntimeError('lost guard')
 p=subprocess.run(['pdflatex','-no-shell-escape','-halt-on-error','-interaction=nonstopmode','standalone.tex'],cwd=HERE,text=True,capture_output=True,timeout=120)
 if p.returncode:raise RuntimeError('LaTeX compilation failed '+p.stdout[-2500:])
log=(HERE/'standalone.log').read_text(errors='replace')
if re.search(r'Overfull \\hbox|LaTeX Warning: (?:Reference|Citation).*undefined|There were undefined references',log):raise ValueError('layout or reference issue')
files=('annual_corrected.json','annual_corrected.csv','CORRECTION.md','annual_correction.tex','standalone.tex','standalone.pdf')
out={'status':'pass_additive_correction_report','utc':datetime.now(timezone.utc).isoformat(),'source_sha256':hashlib.sha256((HERE/'NUMERICAL_VERIFIED.json').read_bytes()).hexdigest(),'files':{n:hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in files},'rank_changes':changes,'pdf_no_shell_escape':True,'layout_warnings':False}
with (HERE/'REPORT_VERIFIED.json').open('x') as f:json.dump(out,f,sort_keys=True,indent=2);f.write('\n')
print(json.dumps(out,sort_keys=True),flush=True)
