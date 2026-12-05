"""Aggregate 30s sampled net-long quote marks by preselected validation thresholds."""
import argparse,json
from pathlib import Path
import numpy as np,pandas as pd
from historical_targets import conservative_net_long
from study import STEP

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',default='runs/historical_extensions');p.add_argument('--depth-dir',default='runs/historical_depth');p.add_argument('--out',default='runs/historical_report/signal_sampled.json');p.add_argument('--allow-incomplete',action='store_true');a=p.parse_args();root=Path(a.root);files=sorted(root.glob('h*_*_selection.json'))
 if not files or (len(files)!=216 and not a.allow_incomplete):raise ValueError(f'full run incomplete: {len(files)}/216')
 q=pd.concat([pd.read_parquet(x,columns=['t','gate_bid','gate_ask','gate_bid_qty','gate_ask_qty']) for x in sorted(Path(a.depth_dir).glob('*.parquet'))],ignore_index=True).sort_values('t').drop_duplicates('t').reset_index(drop=True);t=q.t.to_numpy('int64');bid=q.gate_bid.to_numpy(float);ask=q.gate_ask.to_numpy(float);bq=q.gate_bid_qty.to_numpy(float);aq=q.gate_ask_qty.to_numpy(float);results=[]
 for pth in files:
  s=json.loads(pth.read_text());f=pd.read_parquet(root/pth.name.replace('_selection.json','_forecasts.parquet'));idx=np.searchsorted(t,f.t.to_numpy('int64'));assert np.array_equal(t[idx],f.t.to_numpy('int64'));h=s['horizon_seconds']//30;maxret=np.full(len(idx),-np.inf);hit=np.zeros(len(idx),bool);usable=np.zeros(len(idx),bool)
  for k in range(1,h+1):
   j=np.minimum(idx+k,len(t)-1);net,ok=conservative_net_long(ask[idx],bid[j],aq[idx],bq[j]);ok &= t[j]==t[idx]+k*STEP;usable|=ok;maxret=np.maximum(maxret,np.where(ok,net,-np.inf));hit |= ok & (net>=.002)
  bins=np.searchsorted(s['validation_signal_thresholds_usdt'],f.prediction_change.to_numpy(),side='right');
  for k in range(5):
   choose=bins==k;known=choose&usable;terminal=choose&np.isfinite(f.net_return_at_horizon.to_numpy(float));results.append({**{z:s[z] for z in ('horizon_seconds','fold','seed','features','model')},'bin':k,'all_origins':len(idx),'signals':int(choose.sum()),'signal_fraction':float(choose.mean()),'sampled_quote_usable':int(known.sum()),'unresolved_no_usable_quote':int((choose&~usable).sum()),'sampled_hit_0_2pct_count':int((choose&hit).sum()),'sampled_hit_0_2pct_fraction_of_usable':float(hit[known].mean()) if known.any() else None,'mean_best_sampled_net_return':float(maxret[known].mean()) if known.any() else None,'terminal_resolved':int(terminal.sum()),'mean_terminal_net_return':float(f.net_return_at_horizon.to_numpy(float)[terminal].mean()) if terminal.any() else None})
 Path(a.out).parent.mkdir(parents=True,exist_ok=True);Path(a.out).write_text(json.dumps({'assumption':'0.001 BTC, displayed top size at entry and sampled exits, 5 bps per side, immediate fills, no slippage/latency/queue; overlapping signals; sampled quote marks only, not verified fills or continuous barrier hits','signals':results},indent=2));print('sampled signal outcomes complete',flush=True)
if __name__=='__main__':main()
