"""Create a concise, reproducible predictive-score report from aggregate tables."""
import json,statistics,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 x=json.loads((HERE/'predictive_scores.json').read_text());v=json.loads((HERE/'VERIFIED.json').read_text())
 if v.get('status')!='pass_aggregate_scores' or x.get('source_score_count')!=108:raise ValueError('verified aggregate missing')
 rows=[]
 for c in ('X1','X1H'):
  for arm in ('A','N'):
   for version in ('raw','C_adjusted'):
    subset=[r for r in x['prediction'] if r['condition']==c and r['arm']==arm and r['screen']=='all' and r['version']==version]
    if len(subset)!=3 or {r['fold'] for r in subset}!={1,2,3}:raise ValueError('incomplete folds')
    metrics={name:statistics.fmean(r['metrics'][name]['mean'] for r in subset) for name in ('direction_log_loss','direction_brier','joint_log_loss')}
    rows.append((c,arm,version,metrics))
 heading=['# Phase 5A predictive scoring addendum','','These are unweighted means of the three fold-level means, each of which averages nine crossed seed pairs. Dates repeat across seed pairs; these are descriptive summaries, not independent samples. Direction metrics use observed hits, and joint log loss includes observed neither outcomes. C-adjusted probabilities are scoring-only and do not change trades.','', '| Condition | Gate | Probability | Direction log loss | Direction Brier | Joint log loss |','|---|---|---|---:|---:|---:|']
 tex=[r'\section{Supplementary predictive scores}',r'The following descriptive metrics average the three fold means, each over nine crossed seed pairs. Shared dates are repeated across pairs. Direction metrics use observed hits; joint log loss also includes observed neither outcomes. The C-adjusted slope is used for scoring only and does not change trading decisions.',r'\begin{table}[H]\centering\small\begin{tabular}{lllrrr}\hline',r'Condition & Gate & Probability & Direction LL & Brier & Joint LL \\ \hline']
 for c,a,version,m in rows:
  heading.append(f"| {c} | {a} | {version} | {m['direction_log_loss']:.6f} | {m['direction_brier']:.6f} | {m['joint_log_loss']:.6f} |")
  escaped=version.replace('_',r'\_')
  tex.append(f"{c} & {a} & {escaped} & {m['direction_log_loss']:.6f} & {m['direction_brier']:.6f} & {m['joint_log_loss']:.6f} " + r'\\')
 heading.extend(['','Complete per-fold, per-screen, raw and adjusted metrics, reliability bins, gate summaries, unique-bank expert scores, C slopes, and valid/undefined counts are in `predictive_scores.json`. These results are retrospective, gross and conditional on fixed fitted models.'])
 tex.extend([r'\hline\end{tabular}\caption{Descriptive predictive metrics; LL denotes log loss.}\end{table}',r'Complete per-fold and per-screen tables, calibration bins, gate summaries and unique-bank expert scores are in the accompanying machine-readable addendum. These results are retrospective and conditional on the fitted models.'])
 (HERE/'PREDICTIVE_REPORT.md').write_text('\n'.join(heading)+'\n');(HERE/'predictive_addendum.tex').write_text('\n'.join(tex)+'\n')
 (HERE/'predictive_standalone.tex').write_text('\\documentclass{article}\n\\usepackage{float}\n\\begin{document}\n\\input{predictive_addendum.tex}\n\\end{document}\n')
 for _ in range(2):subprocess.run(['pdflatex','-no-shell-escape','-interaction=nonstopmode','-halt-on-error','predictive_standalone.tex'],cwd=HERE,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,check=True,timeout=120)
 log=(HERE/'predictive_standalone.log').read_text(errors='replace')
 if 'Overfull \\hbox' in log or 'undefined reference' in log.lower():raise ValueError('LaTeX layout failure')
 text=subprocess.check_output(['pdftotext','-layout',str(HERE/'predictive_standalone.pdf'),'-'],text=True,timeout=60)
 if 'Supplementary predictive scores' not in text:raise ValueError('compiled report missing text')
 print('predictive markdown, LaTeX and PDF generated and checked')
if __name__=='__main__':main()
