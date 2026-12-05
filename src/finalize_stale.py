"""Wait for all stress fits, verify pairs, and prepare public aggregates."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def main():
 p=argparse.ArgumentParser();p.add_argument('--wait',action='store_true');p.add_argument('--publish',action='store_true');p.add_argument('--expected-head');a=p.parse_args();root=Path('runs/stale_stress')
 while True:
  files=list(root.glob('*_selection.json'))
  if len(files)==36:
   try:
    for f in files:json.loads(f.read_text())
    break
   except (ValueError,OSError):pass
  if not a.wait:raise SystemExit(f'stress fits incomplete: {len(files)}/36')
  time.sleep(20)
 print('phase=stale_verification_and_aggregation',flush=True);subprocess.run([sys.executable,'src/summarize_stale.py'],check=True);summary=json.loads((root/'analysis/results.json').read_text());vol=json.loads(Path('runs/volatility_selector/results.json').read_text());scores=summary['scores'];paired={x['comparison']:x for x in summary['paired']};report=Path('reports/stale-stress.json');report.write_text(json.dumps(summary,indent=2)+'\n')
 lines=['# Current versus mixed-age OKX stress test','', 'Four chronological evaluation folds and three fixed seeds, on identical origins. The mixed models receive a timing indicator and corrected one-bar-old features on a 50/50 Bernoulli training draw; the draw order is identical for both mixed models. Original 16-input models have no timing indicator. Both mixed models use the same tuning budget and a fixed 50/50 inner-validation draw. The mix is a stress-test design, not an estimate of actual feed latency. July–August 2026 is excluded.','','| Model | Current OKX MAE | Delayed OKX MAE |','|---|---:|---:|']
 for label,key in [('Persistence','persistence'),('Gate-only network','stress_gate_only'),('Original nonlinear','original_nonlinear'),('Mixed nonlinear','stress_nonlinear'),('Original MoE','original_moe'),('Mixed MoE','stress_moe')]:
  c=scores[key] if key=='persistence' else scores[key+'_current'];d=scores[key] if key=='persistence' else scores[key+'_delayed'];lines.append(f'| {label} | {c:.6f} | {d:.6f} |')
 lines+=['','## Paired differences','', 'Negative mixed-minus-original means that mixed training reduced MAE; negative mixed-minus-Gate means the cross-venue model improved on the Gate-only model. Intervals use seven-day day-block resampling with seeds combined within each date.','','| Comparison | MAE difference USDT | 95% interval | Quarters below / above zero |','|---|---:|---|---:|']
 for key,z in paired.items():lines.append(f"| {key} | {z['difference_usdt']:+.6f} | [{z['ci_7day'][0]:+.6f}, {z['ci_7day'][1]:+.6f}] | {z['quarters_negative']} / {z['quarters_positive']} |")
 lines+=['', 'Raw per-origin forecasts remain local; checkpoint states include optimizer, random state, preprocessing and input manifest. The input manifest hashes names and sizes, not content. Data and model design are developmental and do not constitute fresh confirmation. See `volatility-selector.md` for the separate 15-minute selector, downside and quote-coverage analysis.']
 Path('reports/stale-stress.md').write_text('\n'.join(lines)+'\n');os.environ.setdefault('MPLCONFIGDIR','/tmp/btc-regime-moe-mpl');fig,ax=plt.subplots(figsize=(11,4));names=['Gate-only','Original NN','Mixed NN','Original MoE','Mixed MoE'];keys=['stress_gate_only','original_nonlinear','stress_nonlinear','original_moe','stress_moe'];x=np.arange(len(keys));ax.bar(x-.18,[scores[k+'_current'] for k in keys],.36,label='current OKX');ax.bar(x+.18,[scores[k+'_delayed'] for k in keys],.36,label='one-bar old OKX');ax.axhline(scores['persistence'],color='black',label='persistence');ax.set_xticks(x,names);ax.set_ylabel('MAE (USDT)');ax.legend();fig.tight_layout();Path('reports/figures').mkdir(exist_ok=True,parents=True);fig.savefig('reports/figures/stale_stress.png',dpi=150);plt.close(fig);print('phase=stale_aggregate_complete',flush=True)
 if a.publish:
  head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();status=subprocess.check_output(['git','status','--porcelain'],text=True).splitlines();allowed={'?? reports/stale-stress.json','?? reports/stale-stress.md','?? reports/figures/stale_stress.png'}
  if (a.expected_head and head!=a.expected_head) or any(x not in allowed for x in status):print('publish skipped: repository changed or contains other changes',flush=True);return
  subprocess.run(['git','add','reports/stale-stress.json','reports/stale-stress.md','reports/figures/stale_stress.png'],check=True);subprocess.run(['git','commit','-m','Report paired stale-feed stress results'],check=True);subprocess.run(['git','-c','credential.helper=','-c','credential.helper=!gh auth git-credential','push'],check=True);print('phase=stale_published',flush=True)
if __name__=='__main__':main()
