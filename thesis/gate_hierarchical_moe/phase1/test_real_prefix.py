"""Real BTC prefix perturbation for data-dependent features and replay."""
from pathlib import Path
import numpy as np,pandas as pd
from features import feature_chunk
from simulator import replay
P=Path(__file__).resolve().parent;x=np.memmap(P/'../../studies/gate_midpoint_05pct/cache/midpoint_100ms.dat',mode='r',dtype='float64');base=1625097600000
f=pd.read_csv(P/'data/phase0_corrected.csv',usecols=['decision_utc_ms','eligible_at_t']);rows=f[(f.eligible_at_t==1)&(f.decision_utc_ms>=1640995200000)&(f.decision_utc_ms<1643673600000)].iloc[[100,2000,5000]]
for t in rows.decision_utc_ms:
 i=(int(t)-base)//100;local=np.asarray(x[i-18000:i+6002]).copy();a=feature_chunk(local,np.array([18000]),np.array([True]));local[18001:]=np.nan;b=feature_chunk(local,np.array([18000]),np.array([True]));np.testing.assert_array_equal(a,b)
 # Keep all prices through the decision; later modifications must not alter
 # entry instruction recorded at or before that exact tick.
 original=np.asarray(x[i-600:i+601]).copy();mutated=original.copy();mutated[601:]=np.nan
 r1=replay(original,{600:(1.,.9)},0,start_slot=0);r2=replay(mutated,{600:(1.,.9)},0,start_slot=0)
 before=lambda r:[e for e in r['events'] if e[0]<=600];assert before(r1)==before(r2)
print('PASS_REAL_PREFIX_FEATURES',len(rows),'features_unchanged_under_future_deletion')
