"""Recompute hit/timeout/gap P&L contributions from all saved ledgers."""
from pathlib import Path
import json,numpy as np,pandas as pd
P=Path(__file__).resolve().parent;B=P.parent/'gate_hierarchical_moe_phase1b_20261219';old=pd.read_csv(B/'review/trade_attribution.csv');out=[]
for p in sorted((B/'runs').glob('fold*_seed*/budget*/*_replay.json')):
 r=json.loads(p.read_text())
 for reason in ('hit','timeout','gap'):
  t=[q for q in r['trades'] if q['reason']==reason];v=np.array([q['return'] for q in t]);row={'fold':r['fold'],'seed':r['seed'],'budget':r['budget'],'arm':r['arm'],'replay':r['mode'],'exit_reason':reason,'count':len(t),'account_pnl_sum':sum(q['pnl'] for q in t),'mean_gross_bps':float(v.mean()*10000) if len(v) else None,'additive_log_return':float(np.log1p(v).sum()) if len(v) and np.all(v>-1) else (0 if not len(v) else None)}
  q=old[(old.fold==r['fold'])&(old.seed==r['seed'])&(old.budget==r['budget'])&(old.arm==r['arm'])&(old.replay==r['mode'])&(old.exit_reason==reason)];assert len(q)==1 and q['count'].iloc[0]==len(t)
  if len(t):assert abs(q['mean_gross_bps'].iloc[0]-row['mean_gross_bps'])<1e-9 and abs(q['additive_log_return'].iloc[0]-row['additive_log_return'])<1e-9
  out.append(row)
assert len(out)==432;pd.DataFrame(out).to_csv(P/'results/exit_attribution.csv',index=False);print('EXIT_ATTRIBUTION_PASS',len(out))
