"""Describe observed gap exits; never remove a trade for a future gap."""
from pathlib import Path
import glob,json,datetime as dt
import numpy as np,pandas as pd
P=Path(__file__).resolve().parent;B=P.parent/'gate_hierarchical_moe';grid=np.memmap(P/'../../studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64');base=16250976000;rows=[]
for p in sorted((B/'runs/phase1').glob('fold*_seed*/*_arm*.json')):
 d=json.loads(p.read_text())
 for trade in d['trades']:
  if trade['reason']!='gap':continue
  e=int(trade['entry_slot']);exit=int(trade['exit_slot']);missing=int(trade['unmarked_slots']);last=exit-missing-1;v=float(grid[last-base]);recovery=float(grid[exit-base]);assert np.isfinite(v) and np.isfinite(recovery) and not np.isfinite(grid[last-base+1]);side=trade['side'];start=trade['entry_price'];rows.append({'fold':d['fold'],'seed':d['seed'],'arm':d['arm'],'replay':d['mode'],'entry_utc':dt.datetime.fromtimestamp(e/10,dt.timezone.utc).isoformat(),'exit_utc':dt.datetime.fromtimestamp(exit/10,dt.timezone.utc).isoformat(),'side':side,'entry_price':start,'last_before_gap':v,'recovery_price':recovery,'unmarked_seconds':missing/10,'pre_gap_gross_return':side*(v/start-1),'gap_jump_gross_return':side*(recovery-v)/start,'total_gross_return':trade['return'],'account_pnl':trade['pnl']})
pd.DataFrame(rows).to_csv(P/'results/gap_exit_audit.csv',index=False);print('GAP_EXITS',len(rows),'EXAMPLE',next((x for x in rows if x['entry_utc']=='2023-11-15T18:11:00.100000+00:00' and x['side']==1),None),flush=True)
