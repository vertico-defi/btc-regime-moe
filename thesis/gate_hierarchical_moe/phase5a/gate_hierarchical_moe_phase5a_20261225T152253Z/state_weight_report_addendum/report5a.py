"""Create a thesis-ready descriptive state-weight diagnostic table."""
import json,statistics,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 x=json.loads((HERE/'state_weights.json').read_text());v=json.loads((HERE/'VERIFIED.json').read_text())
 if v.get('status')!='pass_state_weight_addendum' or len(x['rows'])!=1944:raise ValueError('verified diagnostic missing')
 lines=['# Phase 5A state-weight diagnostic','','The all-hit rows below include only validation- and evaluation-supported states. Each configuration has 45 repeated gate-seed rows representing 15 unique fold/upstream/state cells; shared dates and gate seeds are not independent. A positive log-loss difference means the validation-selected expert did worse than the equal mixture on evaluation hits.','', '| Condition | Gate | Mean selected weight | Mean selected-minus-equal log loss | Stable winner rows |','|---|---|---:|---:|---:|']
 tex=[r'\section{State-weighted expert allocation}',r'For validation- and evaluation-supported states, the table averages posterior-weighted allocations on observed evaluation hits. Each configuration has 45 repeated gate-seed rows representing 15 unique fold/upstream/state cells; shared dates and gate seeds are not independent. A positive log-loss difference means the validation-selected expert was worse than the equal mixture. State identifiers are local to a fold.',r'\begin{table}[H]\centering\small\begin{tabular}{llrrr}\hline',r'Condition & Gate & Mean weight & Loss difference & Stable rows \\ \hline']
 for c in ('X1','X1H'):
  for arm in ('A','N'):
   rows=[r for r in x['rows'] if r['condition']==c and r['arm']==arm and r['screen']=='all' and r['B_validation_supported'] and r['E_supported']]
   unique={(r['fold'],r['upstream_seed'],r['state']) for r in rows}
   if len(rows)!=45 or len(unique)!=15:raise ValueError('supported state inventory')
   weight=statistics.fmean(r['preselected_mean_gate_weight'] for r in rows);loss=statistics.fmean(r['E_preselected_minus_equal_log_loss'] for r in rows);stable=sum(r['winner_stable'] for r in rows)
   lines.append(f'| {c} | {arm} | {weight:.6f} | {loss:+.6f} | {stable}/45 |')
   tex.append(f'{c} & {arm} & {weight:.6f} & {loss:+.6f} & {stable}/45 ' + r'\\')
 lines.extend(['','Unsupported states retain the registered equal-mixture fallback. Complete rows and support flags are in `state_weights.json`. This descriptive comparison does not imply a causal effect of state labels or gate weights.'])
 tex.extend([r'\hline\end{tabular}\caption{State-weighted allocation to the validation-selected expert on evaluation hits.}\end{table}',r'Unsupported states retain the equal-mixture fallback. This descriptive comparison does not imply a causal effect of state labels or gate weights.'])
 (HERE/'STATE_WEIGHT_REPORT.md').write_text('\n'.join(lines)+'\n');(HERE/'state_weight_addendum.tex').write_text('\n'.join(tex)+'\n');(HERE/'state_weight_standalone.tex').write_text('\\documentclass{article}\n\\usepackage{float}\n\\begin{document}\n\\input{state_weight_addendum.tex}\n\\end{document}\n')
 for _ in range(2):subprocess.run(['pdflatex','-no-shell-escape','-interaction=nonstopmode','-halt-on-error','state_weight_standalone.tex'],cwd=HERE,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,check=True,timeout=120)
 log=(HERE/'state_weight_standalone.log').read_text(errors='replace')
 if 'Overfull \\hbox' in log or 'undefined reference' in log.lower():raise ValueError('LaTeX layout failure')
 text=subprocess.check_output(['pdftotext','-layout',str(HERE/'state_weight_standalone.pdf'),'-'],text=True,timeout=60)
 if 'State-weighted expert allocation' not in text:raise ValueError('compiled report missing text')
 print('state-weight markdown, LaTeX and PDF generated and checked')
if __name__=='__main__':main()
