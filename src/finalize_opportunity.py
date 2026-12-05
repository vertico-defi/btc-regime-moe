"""After all local fits finish, verify and commit aggregate reports; no network access."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def main():
 p=argparse.ArgumentParser();p.add_argument('--wait',action='store_true');p.add_argument('--commit',action='store_true');p.add_argument('--expected-head');a=p.parse_args();root=Path('runs/opportunity_v2')
 while True:
  files=list(root.glob('*_selection.json'))
  if len(files)==36:
   try:
    for f in files:json.loads(f.read_text())
    break
   except (ValueError,OSError):pass
  if not a.wait:raise SystemExit(f'probability fits incomplete: {len(files)}/36')
  time.sleep(20)
 print('phase=opportunity_verification_and_aggregation',flush=True);subprocess.run([sys.executable,'src/summarize_opportunity.py'],check=True);r=json.loads((root/'analysis/results.json').read_text());Path('reports/opportunity-probability.json').write_text(json.dumps(r,indent=2)+'\n');lines=['# Sampled 15-minute opportunity probabilities','', 'The earlier Gate study’s primary scenario used a +20 bps net target, no stop and a 30-minute timeout. Its documented sensitivity used a −25 bps stop and a 15-minute timeout. This experiment uses that sensitivity as a 30-second sampled-trigger proxy, not the primary scenario or a recreation of its continuous feed and 500 ms fills. Entry uses the first subsequent grid snapshot whose book was available at least 500 ms after decision. The timeout is 15 minutes after that sampled entry. Profit or stop coinciding with the timeout grid point is excluded as an ambiguous tie.','', 'Fixed-size assumptions: 0.001 BTC, displayed top size on both sides, 5 bps on each side; P&L thresholds use entry gross notional. A target/loss outcome means an observed grid mark, not a confirmed delayed fill. Missing entry, missing or insufficient quote depth before the first observed outcome, and deadline ties are excluded and counted; continuous intrabar first passage, slippage, queue and market impact are unresolved for every case. The label window conservatively purges 31 bars before splits.','','## Evaluation','', 'Multiclass Brier is the mean sum of squared errors across target-first, stop-first and timeout probabilities; target Brier is the binary score for target-first. Lower is better. The selected group uses each model’s 95th-percentile target probability on inner validation; evaluation rates can differ. Downside is the minimum sampled net quote return through the first observed outcome, clipped at zero.','', '| Model | Origins per seed | Multiclass Brier | Target Brier | Selected per seed | Actual signal rate | Target-first selected | Mean downside selected |','|---|---:|---:|---:|---:|---:|---:|---:|']
 for z in r['groups']:lines.append(f"| {z['model']} | {z['population_per_seed']:,.0f} | {z['multiclass_brier']:.5f} | {z['target_brier']:.5f} | {z['selected_per_seed']:,.0f} | {z['signal_rate']:.2%} | {z['target_first_selected']:.2%} | {z['downside_selected']:.3%} |")
 lines+=['','## Paired seven-day intervals','','| Comparison | Difference | 95% interval |','|---|---:|---|']
 for z in r['paired_brier']:lines.append(f"| {z['comparison']} | {z['difference']:+.6f} | [{z['ci_7day'][0]:+.6f}, {z['ci_7day'][1]:+.6f}] |")
 for z in r['paired_selection']:lines.append(f"| {z['a']} − {z['b']} {z['metric']} | {z['difference']:+.4%} | [{z['ci_7day'][0]:+.4%}, {z['ci_7day'][1]:+.4%}] |")
 lines+=['','## Label accounting','', 'Reason counts below cover all UTC grid decisions in the four evaluation quarters with a full 31-bar split purge, before feature eligibility. `entry_missing`, `path_missing_or_depth`, and `barrier_timeout_tie` are unresolved and not assigned a class. A target or loss observed before a later missing quote retains its already-observed class.','','| Evaluation start | Target | Stop | Timeout | Entry missing | Path missing/depth | Deadline tie |','|---|---:|---:|---:|---:|---:|---:|']
 for fold,c in r['evaluation_grid_reason_counts_before_feature_filters'].items():lines.append(f"| {fold} | {c.get('profit_target',0):,} | {c.get('loss_limit',0):,} | {c.get('timeout',0):,} | {c.get('entry_missing',0):,} | {c.get('path_missing_or_depth',0):,} | {c.get('barrier_timeout_tie',0):,} |")
 lines+=['','Calibration bins and fold/seed counts are in `opportunity-probability.json`. Scores are conditional on labels being observable; excluded paths can differ systematically. Data and model design remain developmental. July–August 2026 and later dates are excluded from selection.','', 'Exact source protocol: `studies/gate_target_replay/PROTOCOL.md` in the local research workspace. The earlier sensitivity used 1,000 USDT gross notional, multi-level fills, 500 ms order latency, and continuous sequence-validated updates; this proxy instead uses the requested 0.001 BTC top-level scenario and coarse 30-second observations.']
 Path('reports/opportunity-probability.md').write_text('\n'.join(lines)+'\n');os.environ.setdefault('MPLCONFIGDIR','/tmp/btc-regime-moe-mpl');fig,ax=plt.subplots(figsize=(6,5));
 for name in ('volatility','nonlinear','moe'):
  z=[q for q in r['calibration'] if q['model']==name];ax.plot([q['mean_probability'] for q in z],[q['observed_frequency'] for q in z],marker='o',label=name)
 ax.plot([0,1],[0,1],color='black',ls='--',label='perfect');ax.set(xlabel='Mean target-first probability',ylabel='Observed target-first frequency',title='Development calibration');ax.legend();fig.tight_layout();Path('reports/figures').mkdir(parents=True,exist_ok=True);fig.savefig('reports/figures/opportunity_calibration.png',dpi=150);plt.close(fig);print('phase=opportunity_aggregate_complete',flush=True)
 if a.commit:
  head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();status=subprocess.check_output(['git','status','--porcelain'],text=True).splitlines();allowed={'?? reports/opportunity-probability.json','?? reports/opportunity-probability.md','?? reports/figures/opportunity_calibration.png'}
  if (a.expected_head and head!=a.expected_head) or any(x not in allowed for x in status):print('commit skipped: repository changed or contains other changes',flush=True);return
  subprocess.run(['git','add','reports/opportunity-probability.json','reports/opportunity-probability.md','reports/figures/opportunity_calibration.png'],check=True);subprocess.run(['git','commit','-m','Report sampled opportunity probability development'],check=True);print('phase=opportunity_local_commit_complete (offline; no network used)',flush=True)
if __name__=='__main__':main()
