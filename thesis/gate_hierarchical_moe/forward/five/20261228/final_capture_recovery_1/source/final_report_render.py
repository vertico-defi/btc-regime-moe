"""Render a private, provisional final original-cohort report from a capture.

This never reads or controls a service. Independent retirement, accounting,
visual document and report acceptance checks remain mandatory.
"""
import csv,hashlib,io,json,os,shutil,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
from final_report_metrics import analyze
import final_coverage
from five_pilot_plan import evaluate
ROOT=Path(__file__).resolve().parents[1]

def _write(path,data):
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
def _json(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def _csv(rows,fields):
 s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows);return s.getvalue().encode()
def _escape(s):
 x=str(s);return ''.join({'\\':r'\textbackslash{}','_':r'\_','%':r'\%','&':r'\&','#':r'\#','{':r'\{','}':r'\}','$':r'\$'}.get(ch,ch) for ch in x)
def _sha(data):return hashlib.sha256(data).hexdigest()
def render(capture,output,*,scope,interim_raw=None,identity_raw=None):
 capture=Path(capture).absolute();output=Path(output).absolute();project=ROOT.parent.parent
 if scope=='synthetic':
  base=ROOT/'tmp/synthetic'
  if base not in capture.parents:raise ValueError('synthetic capture scope required')
 elif scope=='production':
  base=project/'thesis_evidence/gate_forward_original18'
  if project!=Path.home()/'TradingUni' or capture.parent!=base:raise ValueError('production capture scope required')
  if Path(sys.executable).resolve()!=(ROOT.parent/'macrohft_benchmark/.venv311/bin/python').resolve() or not sys.flags.isolated or not sys.flags.dont_write_bytecode:raise ValueError('verified isolated interpreter required')
  budget=evaluate()
  if budget.get('status')!='pilot_preflight_pass_pending_independent_review' or not all(budget.get('checks',{}).values()) or shutil.disk_usage(ROOT).free<budget['required_free_bytes']+64*1024**2:raise ValueError('protected storage allowance unavailable')
 else:raise ValueError('invalid report scope')
 if capture.resolve()!=capture or capture.is_symlink() or capture.stat().st_uid!=os.getuid() or capture.stat().st_mode&0o077 or output.parent!=capture or output.exists() or output.is_symlink():raise ValueError('unsafe capture or existing report path')
 if scope=='production' or interim_raw is not None or identity_raw is not None:
  import capture_final_snapshot
  if capture_final_snapshot.verify_existing(capture,interim_raw,identity_raw).get('status')!='partial_capture_integrity_only':raise ValueError('capture integrity is unconfirmed')
 for name in ('final_snapshot.json','MANIFEST.json'):
  if (capture/name).is_symlink() or not (capture/name).is_file():raise ValueError('missing or unsafe capture file')
 raw=(capture/'final_snapshot.json').read_bytes();manifest=(capture/'MANIFEST.json').read_bytes();metrics=analyze(raw,manifest);snap=json.loads(raw);rows=metrics['accounts'];groups=metrics['groups'];daily=metrics['daily_returns'];cp=snap['checkpoint']
 coverage=snap.get('coverage')
 if coverage is not None:
  actual=final_coverage.summarize(cp['t'],rows,snap['minute_metadata'],snap['session_metadata'],snap['events'],cp['missed'])
  if coverage!=actual:raise ValueError('captured coverage differs from metadata')
  coverage_note=f"The journal records {coverage['recorded_decisions']} decisions, including {coverage['late_or_unavailable_decisions']} late or unavailable decisions, and {coverage['session_records']} session records with {coverage['unmatched_starts']} unmatched starts and {coverage['unmatched_stops']} unmatched stops. There are {coverage['distinct_gap_event_times']} distinct recorded account-gap times; outage causes remain unclassified."
 elif scope=='production':raise ValueError('final coverage metadata required')
 else:coverage_note='Late decisions, session history and outage causes require a separate coverage audit.'
 output.mkdir(mode=0o700)
 _write(output/'accounts.csv',_csv(rows,list(rows[0])))
 _write(output/'summary.csv',_csv(groups,list(groups[0])))
 _write(output/'daily_returns.csv',_csv(daily,['utc','account','return','status']))
 _write(output/'metrics.json',_json(metrics))
 _write(output/'provenance.json',_json({'capture_manifest_sha256':_sha(manifest),'snapshot_sha256':_sha(raw),'source_code_sha256':snap['source_code_sha256'],'signature':snap['signature'],'status':'unverified_report_draft'}))
 cutoff=datetime.fromtimestamp(cp['t']/1000,timezone.utc).isoformat();first=metrics['first_decision_utc'] or 'not recorded';missing=max(r['missing_midnights'] for r in rows)
 elapsed='not available' if metrics['first_decision_utc'] is None else str(datetime.fromtimestamp(cp['t']/1000,timezone.utc)-datetime.fromisoformat(metrics['first_decision_utc']))
 min_days=min(r['daily_n'] for r in rows);max_days=max(r['daily_n'] for r in rows)
 table1='\n'.join(f"{('3B' if x['method'] in ('Aj','Nj') else '3A')} {x['method']} & {x['seeds']} & {x['mean_equity']:.2f} & {x['mean_return_pct']:+.3f} & {x['return_min_pct']:+.3f} to {x['return_max_pct']:+.3f} & {x['mean_drawdown_pct']:.3f} & {x['mean_turnover']:.2f} & {x['mean_trades']:.2f} & per account \\\\" for x in groups)
 def sharpe(row):
  v=row['annualized_sharpe'];return '--' if row['daily_n']<30 or v is None else f'{v:.3f}'
 table2='\n'.join(f"{_escape(r['account'])} & {snap['checkpoint']['accounts'][r['account']]['start']:.2f} & {r['cash']:.2f} & {r['equity']:.2f} & {_escape(r['side'])} & {100*r['gross_return']:+.3f} & {sharpe(r)} ({r['daily_n']}) & {100*r['max_drawdown']:.3f} & {r['turnover']} & {r['trades']} \\\\" for r in sorted(rows,key=lambda x:x['account']))
 section=r'''\section{Short prospective paper-trading evaluation of the original six strategies}
This descriptive paper-trading cohort is separate from historical replays and the successor accounts. The first recorded on-time decision was FIRST and the committed cutoff was END (UTC); elapsed time was ELAPSED. All accounts share the same feed and dates. Original native screens and three seeds per method were retained. This draft does not independently establish model deployment timing or all prior data exposure; prospective interpretation requires the separate provenance verification. The capture records MISSED missed slots and MISSING missing midnight marks. Daily returns use consecutive valid UTC midnight marks and do not bridge missing marks; valid return counts range from MINDAYS to MAXDAYS per account. Annualized Sharpe is the daily mean divided by its sample standard deviation times $\sqrt{365}$, with zero risk-free rate; it is undefined for insufficient observations or zero deviation and suppressed below 30 returns. Gross return is marked equity divided by starting wealth minus one. Checkpoint drawdowns have not been independently reconstructed from the fine grid. Turnover is the sum of absolute unit-position changes. COVERAGE Final accounts are flat with no pending actions. Returns, drawdown and turnover include partial days. Midpoint paper execution omits fees, spread charges, slippage and funding. No significance or superiority is inferred.
\begin{table}[htbp]\centering\scriptsize\resizebox{\textwidth}{!}{\begin{tabular}{lrrrrrrrr}
Phase/method & Seeds & Equity USDT & Return \% & Seed range \% & DD \% & Turnover & Trades & Sharpe \\\hline
TABLE1
\end{tabular}}\caption{Equally weighted means of seed-level account metrics; drawdown is the mean of account maxima.}\label{tab:final-original18-methods}\end{table}
\begin{table}[htbp]\centering\scriptsize\resizebox{\textwidth}{!}{\begin{tabular}{lrrrrrrrrr}
Account & Start & Cash & Equity & Position & Return \% & Sharpe (n) & DD \% & Turnover & Trades \\\hline
TABLE2
\end{tabular}}\caption{Individual accounts at the common committed cutoff.}\label{tab:final-original18-accounts}\end{table}
'''.replace('FIRST',_escape(first)).replace('END',_escape(cutoff)).replace('ELAPSED',_escape(elapsed)).replace('MISSED',str(cp['missed'])).replace('MISSING',str(missing)).replace('MINDAYS',str(min_days)).replace('MAXDAYS',str(max_days)).replace('COVERAGE',_escape(coverage_note)).replace('TABLE1',table1).replace('TABLE2',table2)
 _write(output/'original18_section.tex',section.encode());wrapper='\\documentclass{article}\n\\usepackage[margin=1.5cm]{geometry}\n\\usepackage{graphicx}\n\\begin{document}\n\\input{original18_section.tex}\n\\end{document}\n';_write(output/'original18_wrapper.tex',wrapper.encode())
 p=subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error','-no-shell-escape','-jobname=original18_report','original18_wrapper.tex'],cwd=output,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=60)
 if p.returncode:raise RuntimeError('LaTeX compilation failed: '+p.stdout[-4000:])
 check=subprocess.run(['pdftotext','-layout',str(output/'original18_report.pdf'),'-'],capture_output=True,text=True,timeout=30)
 if check.returncode or 'Short prospective paper-trading evaluation' not in check.stdout or any(r['account'] not in check.stdout for r in rows):raise ValueError('PDF text inventory mismatch')
 files={p.name:_sha(p.read_bytes()) for p in output.iterdir() if p.is_file() and not p.is_symlink()};receipt={'status':'draft_requires_independent_acceptance','files':files,'limitations':['Retirement and provenance require independent authentication.','Fine-grid drawdown and visual clipping were not independently checked.','Late decisions and outage causes require coverage audit.']};_write(output/'REPORT_MANIFEST.json',_json(receipt))
 return {'status':receipt['status'],'output':str(output),'accounts':len(rows),'groups':len(groups),'pdf_text_inventory_checked':True,'report_manifest_sha256':_sha((output/'REPORT_MANIFEST.json').read_bytes())}
