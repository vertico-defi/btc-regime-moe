"""Wait for all historical experiments, publish only aggregate artifacts if requested."""
import argparse,json,subprocess,sys,time
from pathlib import Path
import pandas as pd

def main():
 p=argparse.ArgumentParser();p.add_argument('--wait',action='store_true');p.add_argument('--publish',action='store_true');p.add_argument('--expected-head');a=p.parse_args();root=Path('runs/historical_extensions');out=Path('runs/historical_report')
 while True:
  files=list(root.glob('h*_*_selection.json'))
  if len(files)==216:
   try:
    for f in files:json.loads(f.read_text())
    break
   except (ValueError,OSError):pass
  if not a.wait:raise SystemExit(f'extensions incomplete: {len(files)}/216')
  time.sleep(20)
 print('phase=aggregate_results',flush=True)
 for command in ([sys.executable,'src/historical_report.py','baseline'],[sys.executable,'src/historical_report.py','extensions'],[sys.executable,'src/signal_outcomes.py']):subprocess.run(command,check=True)
 summaries=json.loads((out/'extension_summary.json').read_text());depth=json.loads((out/'depth_paired_summary.json').read_text());signal=json.loads((out/'signal_sampled.json').read_text())['signals'];s=pd.DataFrame(signal);rows=[]
 for key,g in s.groupby(['horizon_seconds','features','model','bin']):
  usable=g.sampled_quote_usable.sum();terminal=g.terminal_resolved.sum();rows.append({'horizon_seconds':key[0],'features':key[1],'model':key[2],'bin':key[3],'signals':int(g.signals.sum()),'signal_fraction':float(g.signals.sum()/g.all_origins.sum()),'sampled_usable':int(usable),'unresolved':int(g.unresolved_no_usable_quote.sum()),'sampled_hit_fraction':float(g.sampled_hit_0_2pct_count.sum()/usable) if usable else None,'mean_best_sampled_net_return':float((g.mean_best_sampled_net_return.fillna(0)*g.sampled_quote_usable).sum()/usable) if usable else None,'mean_terminal_net_return':float((g.mean_terminal_net_return.fillna(0)*g.terminal_resolved).sum()/terminal) if terminal else None})
 Path('reports/historical-extensions.json').write_text(json.dumps({'horizons':summaries,'paired_depth':depth,'sampled_signals':rows,'assumptions':'0.001 BTC; 5 bps each side; displayed top quote size; instantaneous fills; no queue, latency or slippage; future 30s quote observations only; overlapping signals; sampled hit is not a verified execution or continuous barrier outcome; validation-derived signal quantiles; seed results are not independent'},indent=2)+'\n')
 lines=['# Historical depth and horizon development results','','All model MAEs are USDT on identical eligible origins within each horizon. Rows pool four evaluation quarters and three seed runs; seed runs are not independent observations. Training and model selection use dates before each evaluation quarter; July–August 2026 is excluded. Seven-day paired block intervals are in the accompanying JSON.','','| Horizon | Inputs | Model | Persistence MAE | Model MAE | Skill | Delayed OKX MAE |','|---:|---|---|---:|---:|---:|---:|']
 for r in summaries:lines.append(f"| {r['horizon_seconds']}s | {r['features']} | {r['model']} | {r['persistence_mae']:.5f} | {r['model_mae']:.5f} | {r['skill_vs_persistence']:.3%} | {r['delay_mae']:.5f} |")
 lines+=['','## Paired depth effect','','Negative depth-minus-basic means deeper features reduced MAE; intervals resample seven-day blocks.','','| Horizon | Model | Depth − basic MAE | 95% interval |','|---:|---|---:|---|']
 for r in depth:lines.append(f"| {r['horizon_seconds']}s | {r['model']} | {r['depth_minus_basic_mae_usdt']:+.5f} | [{r['depth_minus_basic_7day_ci_usdt'][0]:+.5f}, {r['depth_minus_basic_7day_ci_usdt'][1]:+.5f}] |")
 lines+=['','## Signal-strength quote marks','','The accompanying `historical-extensions.json` gives five inner-validation-selected prediction bins for each horizon and model, with signal rate, usable quotes, sampled +0.2% net quote marks, and mean returns. The bars cannot resolve intrabar first passage, queue position, latency, market impact, or actual fills. These are quote-based hypothetical marks—not a trading backtest. Assumptions: 0.001 BTC, displayed top size on both sides, 5 bps each side, immediate fills, no slippage, and overlapping signals.','', 'The delay test uses the previous archived OKX observation and recomputes its age and midpoint difference against the current Gate midpoint. Exchange timestamps are assumed immediately available; actual historical receive times are unavailable.','', 'The 20-epoch ceiling can bind; selected epochs and learning curves are in local resumable checkpoints. Manifest hashes use file names and sizes, not content hashes.']
 Path('reports/historical-extensions.md').write_text('\n'.join(lines)+'\n');print('phase=aggregate_complete',flush=True)
 if a.publish:
  head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip();status=subprocess.check_output(['git','status','--porcelain'],text=True).splitlines();allowed={'?? reports/historical-extensions.json','?? reports/historical-extensions.md'}
  if (a.expected_head and head!=a.expected_head) or any(x not in allowed for x in status):print('publish skipped: repository changed or contains other changes',flush=True);return
  subprocess.run(['git','add','reports/historical-extensions.json','reports/historical-extensions.md'],check=True);subprocess.run(['git','commit','-m','Report historical depth and horizon development results'],check=True);subprocess.run(['git','-c','credential.helper=','-c','credential.helper=!gh auth git-credential','push'],check=True);print('phase=published',flush=True)
if __name__=='__main__':main()
