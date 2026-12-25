"""Create a thesis-ready unique-package routing-denominator table."""
import json,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 x=json.loads((HERE/'unique_forecasts.json').read_text());v=json.loads((HERE/'VERIFIED.json').read_text())
 if v.get('status')!='pass_unique_forecast_addendum' or len(x['unique_package_routing'])!=9:raise ValueError('verified diagnostic missing')
 lines=['# Phase 5A unique-package routing reachability','','Each row is one distinct fold/upstream package, not six repeated gate-seed/arm comparisons. A reachable origin is a p20 pass whose expert-probability convex hull permits at least two assumed-flat actions.','', '| Fold | Upstream seed | Eligible | p20 | Reachable | Both sides | Threshold only |','|---:|---:|---:|---:|---:|---:|---:|']
 tex=[r'\section{Unique-package routing reachability}',r'Each row is one distinct fold and upstream package, not six repeated gate-seed and arm comparisons. A reachable origin is a p20 pass whose expert-probability convex hull permits at least two assumed-flat actions. The bound is not a bound on profit or later trade differences.',r'\begin{table}[H]\centering\small\begin{tabular}{rrrrrrr}\hline',r'Fold & Seed & Eligible & p20 & Reachable & Both & Threshold \\ \hline']
 for r in x['unique_package_routing']:
  vals=[r[n] for n in ('fold','upstream_seed','eligible','p20','reachable','both_sides','threshold_only')]
  lines.append('| '+' | '.join(str(v) for v in vals)+' |');tex.append(' & '.join(str(v) for v in vals)+' '+r'\\')
 totals=x['unique_package_totals'];lines.extend(['',f"Totals across the nine packages: {totals['eligible']:,} eligible, {totals['p20']:,} p20, {totals['reachable']:,} reachable, {totals['both_sides']:,} both-sides, and {totals['threshold_only']:,} threshold-only origins.",'','Expert probability and logit distributions, along with comparison-specific changed-call counts, are in `unique_forecasts.json`. Repeated histories are not independent samples.'])
 tex.extend([r'\hline\end{tabular}\caption{Unique fold/upstream routing denominators.}\end{table}',r'Expert forecast distributions and comparison-specific changed-call counts are provided in the accompanying machine-readable table. Repeated histories are not independent samples.'])
 (HERE/'ROUTING_REPORT.md').write_text('\n'.join(lines)+'\n');(HERE/'routing_addendum.tex').write_text('\n'.join(tex)+'\n');(HERE/'routing_standalone.tex').write_text('\\documentclass{article}\n\\usepackage{float}\n\\begin{document}\n\\input{routing_addendum.tex}\n\\end{document}\n')
 for _ in range(2):subprocess.run(['pdflatex','-no-shell-escape','-interaction=nonstopmode','-halt-on-error','routing_standalone.tex'],cwd=HERE,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,check=True,timeout=120)
 log=(HERE/'routing_standalone.log').read_text(errors='replace')
 if 'Overfull \\hbox' in log or 'undefined reference' in log.lower():raise ValueError('LaTeX layout failure')
 text=subprocess.check_output(['pdftotext','-layout',str(HERE/'routing_standalone.pdf'),'-'],text=True,timeout=60)
 if 'Unique-package routing reachability' not in text:raise ValueError('compiled report missing text')
 print('routing markdown, LaTeX and PDF generated and checked')
if __name__=='__main__':main()
