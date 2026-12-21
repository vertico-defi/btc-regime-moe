"""Write local review; package aggregate data and verify the ZIP."""
from pathlib import Path
import hashlib,json,zipfile,subprocess,sys
import pandas as pd,numpy as np
import matplotlib;matplotlib.use('Agg')
import matplotlib.pyplot as plt
P=Path(__file__).resolve().parent;R=P/'review';c=pd.read_csv(R/'paired_contrasts.csv');m=pd.read_csv(R/'linked_seed_means.csv');g=pd.read_csv(R/'entry_groups.csv');sig=pd.read_csv(R/'signal_overlap.csv');primary=c[(c['mode']=='calibrated')&(c.contrast=='P2-Q')&(c.block_days==7)].iloc[0];lines=['# Phase 1E: retrospective gross trading diagnostic','',f"The prespecified calibrated P2-minus-Q linked annualized Sharpe difference is **{primary.estimate:+.6f}**, seven-day paired 95% interval **[{primary.lower:+.6f}, {primary.upper:+.6f}]** ({int(primary.valid_draws)} valid draws; {int(primary.undefined_draws)} undefined). The paths are previously examined development years. Midpoint fills, zero costs and synthetic shorts are idealized; no executable profitability, fresh confirmation or nonlinear-gate conclusion follows.",'','| Calibrated contrast | Difference | 95% paired seven-day interval |','|---|---:|---:|']
for r in c[(c['mode']=='calibrated')&(c.block_days==7)].itertuples():lines.append(f'| {r.contrast} | {r.estimate:+.6f} | [{r.lower:+.6f}, {r.upper:+.6f}] |')
lines+=['','| Arm | Mean seed gross return | Mean seed Sharpe | Mean fine-grid drawdown | Mean one-way turnover |','|---|---:|---:|---:|---:|']
for r in m[m['mode']=='calibrated'].itertuples():lines.append(f'| {r.arm} | {100*r.gross_return:+.2f}% | {r.sharpe:.4f} | {100*r.max_drawdown_fine:.2f}% | {r.turnover:,.1f} |')
low=g[(g['mode']=='calibrated')&(g['arm']=='P2')&(g['group']==1)];lines+=['','## Coverage and limitations','',f"Across fold/seed paths, low-volatility disagreement had {int(low.eligible.sum()):,} eligible minutes, {int(low.B_pass.sum()):,} independently passing the breakout screen, {int(low.both_pass.sum()):,} passing both thresholds and {int(low.fills.sum()):,} actual fills. These counts repeat the three breakout seeds and do not represent independent market histories. Full hit/timeout/gap attribution and group definitions are in `entry_groups.csv`.",'','The resampling uses paired calendar days within each year and the same indices across arms and seeds; idle days remain included. The 3- and 14-day sensitivities, seed/year results, day-omission results, signal overlap, forecast scores, reliability counts and original quote-validity flags are supplied. Fine-grid drawdown is reconstructed from each year’s marked minimum, maximum and within-year drawdown; daily-mark drawdown is separate. Flat cash is valid at a missing quote boundary, and open positions are never valued using a future price.','', 'The pilot verifies real nonzero fills and clean-boundary restart; the independent accounting check uses the trade ledger and compounded trade returns. Cached 100 ms exchange timestamps are not proof of local receipt or executable prices. This analysis tests confidence and neutrality under a fixed screen, not a learned nonlinear gate or a functioning mean-reversion expert.']
(P/'REPORT.md').write_text('\n'.join(lines)+'\n');fig,ax=plt.subplots(figsize=(8,4));q=c[(c['mode']=='calibrated')&(c.block_days==7)]
for i,r in enumerate(q.itertuples()):
 if np.isfinite([r.estimate,r.lower,r.upper]).all():ax.errorbar(r.estimate,i,xerr=[[max(0,r.estimate-r.lower)],[max(0,r.upper-r.estimate)]],fmt='o',capsize=3)
 else:ax.text(0,i,'undefined',fontsize=8)
ax.axvline(0,color='black',lw=.8);ax.set_yticks(range(len(q)),q.contrast);ax.set_xlabel('Annualized Sharpe difference');ax.set_title('Paired seven-day bootstrap; retrospective');fig.tight_layout();fig.savefig(R/'contrasts.pdf');fig.savefig(R/'contrasts.png',dpi=180);plt.close(fig)
tex=[r'\section{Phase 1E: retrospective trading replay}',r'The fixed P0, P1, P2, Q and QD conditional direction forecasts were replayed with the same breakout screen and account rules. Results use idealized midpoint fills, synthetic shorts and zero costs; they are retrospective rather than confirmation.',r'\begin{table}[htbp]',r'\centering',r'\caption{Calibrated paired annualized Sharpe differences.}',r'\begin{tabular}{lrrr}',r'\toprule',r'Contrast & Difference & 95\% lower & 95\% upper \\',r'\midrule']
for r in q.itertuples():tex.append(f'{r.contrast} & {r.estimate:+.4f} & {r.lower:+.4f} & {r.upper:+.4f} '+r'\\')
tex.extend([r'\bottomrule',r'\end{tabular}',r'\end{table}',r'The paired block intervals share calendar indices across arms and seeds. They do not establish executable profitability or a nonlinear-gate effect.']);(P/'results_section.tex').write_text('\n'.join(tex)+'\n');(P/'standalone.tex').write_text('\\documentclass{article}\n\\usepackage{booktabs}\\begin{document}\n\\input{results_section.tex}\n\\end{document}\n')
try:subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error','standalone.tex'],cwd=P,check=True,stdout=subprocess.DEVNULL)
except (FileNotFoundError,subprocess.CalledProcessError) as e:(R/'latex_error.txt').write_text(str(e))
files=[]
for p in P.rglob('*'):
 if not p.is_file() or p.is_symlink():continue
 rel=p.relative_to(P)
 if rel.parts[0]=='review' or (rel.parts[0]=='data' and p.name.endswith(('_calibration.json','preparation_checks.json'))) or (rel.parts[0]=='pilot' and p.name=='pilot_check.json') or (len(rel.parts)==1 and (p.suffix in ('.md','.py','.tex','.json') or p.name in ('run.log','test.log','standalone.pdf'))):files.append(p)
files=sorted(set(files));target=P/'phase1e_trading_review_small.zip';entries=[]
with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
 for p in files:
  b=p.read_bytes();rel=str(p.relative_to(P));entries.append({'path':rel,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()});z.writestr(rel,b)
 z.writestr('MANIFEST.json',json.dumps(entries,indent=2))
with zipfile.ZipFile(target) as z:
 assert z.testzip() is None
 for e in entries:
  b=z.read(e['path']);assert len(b)==e['bytes'] and hashlib.sha256(b).hexdigest()==e['sha256']
assert target.stat().st_size<10*1024*1024
h=hashlib.sha256(target.read_bytes()).hexdigest();(P/'archive_sha256.txt').write_text(h+'  '+target.name+'\n');print('ARCHIVE_VERIFIED',target,'bytes',target.stat().st_size,'sha256',h,flush=True)
