"""Wait for full no-stop study and publish aggregate-only report after verification."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def main():
 p=argparse.ArgumentParser();p.add_argument('--wait',action='store_true');p.add_argument('--publish',action='store_true');p.add_argument('--expected-head');a=p.parse_args();root=Path('runs/no_stop')
 while True:
  files=list(root.glob('*_selection.json'))
  if len(files)==36:
   try:
    for f in files:json.loads(f.read_text())
    break
   except (ValueError,OSError):pass
  if not a.wait:raise SystemExit(f'no-stop fits incomplete: {len(files)}/36')
  time.sleep(20)
 print('phase=no_stop_verification_and_aggregation',flush=True);subprocess.run([sys.executable,'src/summarize_no_stop.py'],check=True);r=json.loads((root/'analysis/results.json').read_text());Path('reports/no-stop-selection.json').write_text(json.dumps(r,indent=2)+'\n');lines=['# 30-minute no-stop target selection','', 'The original Gate primary study uses a 1,000 USDT gross long entry by walking asks, 5 bps on each side, at least 500 ms order latency on entry and exit, and a 30-minute timeout measured from the entry fill. A +20 bps net liquidation mark triggers one exit order; it counts as a confirmed target only if its delayed fill still reaches +20 bps. A slipped target exits once without retry. If no trigger occurs, the timeout submits an exit after 30 minutes. No stop is used.','','## 30-second sampled proxy','', 'The main model labels approximate this protocol with the next 30-second book as the first sampled entry after 500 ms and the next sampled book after a target or timeout decision as the delayed exit. They walk the displayed top 20 levels for 1,000 USDT gross, retain exact acquired BTC, apply 5 bps per side, and include slipped target exits and timeout exits in net P&L. Invalid books, insufficient size, missing observations, and a target at the same sampled instant as timeout are unknown. The 30-second grid cannot establish continuous sequence integrity, locate the actual first 500 ms fill, or observe intrabar triggers; these labels and P&Ls are not equivalent to native-feed fills.','','Models use information strictly before decision, four chronological development quarters and three fixed seeds. The final 30 days before each evaluation quarter tune learning rate and stopping epoch; a 62-bar label-end purge prevents targets crossing a split. Thresholds use the 95th percentile of probabilities on earlier inner-validation origins, including those with unknown outcomes; evaluation signal rates may differ. Brier and realized results are conditional on known outcomes. July–August 2026 and later dates are excluded from selection.','', '| Model | Origins / seed | Known outcomes / seed | Brier | Signals / seed | Signal rate | Signal outcome coverage | Confirmed target / known selected | Mean P&L USDT / known selected |','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
 for z in r['groups']:lines.append(f"| {z['model']} | {z['population_per_seed']:,.0f} | {z['known_per_seed']:,.0f} | {z['brier_known']:.6f} | {z['selected_per_seed']:,.0f} | {z['signal_rate']:.2%} | {z['coverage']:.2%} | {z['target_fill_rate_known']:.2%} | {z['mean_pnl_usdt_known']:+.5f} |")
 lines+=['','## Paired seven-day intervals','', '| Comparison | Difference | 95% interval |','|---|---:|---|']
 for z in r['paired_brier']:lines.append(f"| {z['comparison']} Brier | {z['difference']:+.6f} | [{z['ci_7day'][0]:+.6f}, {z['ci_7day'][1]:+.6f}] |")
 for z in r['paired_selection']:
  fmt=(lambda x:f'{x:+.3%}') if z['metric']=='target_fill_rate_known' else (lambda x:f'{x:+.5f}')
  lines.append(f"| {z['a']} − {z['b']} {z['metric']} | {fmt(z['difference'])} | [{fmt(z['ci_7day'][0])}, {fmt(z['ci_7day'][1])}] |")
 lines+=['', 'Seven-day paired day-block resampling uses the same days for each selector and combines seed losses within days. Selector groups can contain different decisions and actual signal rates. Unknown outcomes are excluded from target-rate and P&L denominators; coverage reports how much is missing. Mean P&L includes target fills, slipped target exits, and timeouts with known exits.','', '## Selected timeout losses','', 'Quantiles are 5th / 25th / 50th / 75th / 95th percentiles in bps of entry gross, conditional on a timeout having negative net P&L.','', '| Model | Timeouts / seed | Fraction of timeouts losing | Loss quantiles (bps) |','|---|---:|---:|---|']
 for z in r['groups']:
  q=', '.join(f'{v:.2f}' for v in z['timeout_loss_quantiles_bps']) if z['timeout_loss_quantiles_bps'] else 'none';lines.append(f"| {z['model']} | {z['expiry_per_seed']:,.0f} | {z['expiry_loss_fraction']:.2%} | {q} |")
 lines+=['','## Native-feed verification subset','', f"The existing original study has {r['native_account_grid_matches']} primary-long account entries in the development history that align exactly to eligible 30-second inputs. These are sequential one-account selections, not a representative census. Their separate native-versus-sampled status cross-tab and the out-of-fold native subset scores are in `no-stop-selection.json`; they are not pooled with sampled model training. Matching timestamps do not eliminate entry-selection or sampling differences.",'', '| Native account outcome | Sampled expiry | Sampled target fill | Sampled slipped |','|---|---:|---:|---:|']
 ct=r['native_sampled_confusion']
 for native in ('expiry','target_fill','target_slipped'):lines.append(f"| {native} | {ct.get('expiry',{}).get(native,0)} | {ct.get('target_fill',{}).get(native,0)} | {ct.get('target_slipped',{}).get(native,0)} |")
 lines+=['','Native account labels are reused only for a separately reported, selected-subset out-of-fold check; they do not form the training population.','', 'The selected development architectures and date exposure remain subject to model-selection bias. No fresh confirmation dates were used. Calibration bins, per-fold aggregate signal counts, unknown coverage, and the native subset are included in the companion aggregate JSON; raw books and per-origin predictions remain local.']
 Path('reports/no-stop-selection.md').write_text('\n'.join(lines)+'\n');os.environ.setdefault('MPLCONFIGDIR','/tmp/btc-regime-moe-mpl');fig,ax=plt.subplots(figsize=(6,5));
 for name in ('volatility','nonlinear','moe'):
  z=[q for q in r['calibration'] if q['model']==name];ax.plot([q['mean_probability'] for q in z],[q['observed_frequency'] for q in z],marker='o',label=name)
 ax.plot([0,1],[0,1],color='black',ls='--',label='perfect');ax.set(xlabel='Mean confirmed-target probability',ylabel='Observed target-fill frequency',title='30-second proxy calibration');ax.legend();fig.tight_layout();Path('reports/figures').mkdir(parents=True,exist_ok=True);fig.savefig('reports/figures/no_stop_calibration.png',dpi=150);plt.close(fig);print('phase=no_stop_aggregate_complete',flush=True)
 if a.publish:
  head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();status=subprocess.check_output(['git','status','--porcelain'],text=True).splitlines();allowed={'?? reports/no-stop-selection.json','?? reports/no-stop-selection.md','?? reports/figures/no_stop_calibration.png'}
  if (a.expected_head and head!=a.expected_head) or any(x not in allowed for x in status):print('publish skipped: repository changed or contains other changes',flush=True);return
  subprocess.run(['git','add','reports/no-stop-selection.json','reports/no-stop-selection.md','reports/figures/no_stop_calibration.png'],check=True);subprocess.run(['git','commit','-m','Report 30-minute no-stop opportunity selection'],check=True);subprocess.run(['git','-c','credential.helper=','-c','credential.helper=!gh auth git-credential','push'],check=True);print('phase=no_stop_published',flush=True)
if __name__=='__main__':main()
