"""Phase 3B adapter around the unchanged audited Phase 2 execution engine."""
import time
import numpy as np
import engine
from simulator import replay
from verify import verify_account
from mixture import aggregate

def replay_arrays(fold,seed,arm,t,b,p,groups,grid,cutoff,lo,hi,guard_end,decimal_direction,pilot=False):
 t=np.asarray(t,dtype=np.int64);b=np.asarray(b,dtype=np.float64);p=np.asarray(p,dtype=np.float64);groups=np.asarray(groups,dtype=np.int8)
 if not(len(t)>0 and t.shape==b.shape==p.shape==groups.shape and np.all(np.diff(t)>0) and np.all(t%60000==0) and t[0]>=lo and t[-1]<hi and lo<hi<=guard_end<=engine.END and len(grid)==(hi-lo)//100 and 0<cutoff<1):raise ValueError('invalid replay clock, grid or threshold')
 if not np.isin(groups,range(5)).all():raise ValueError('invalid vote groups')
 if not np.isfinite(b).all() or not np.isfinite(p).all() or ((b<0)|(b>1)|(p<0)|(p>1)).any():raise ValueError('invalid probabilities')
 q=np.column_stack((b*p,b*(1-p),1-b));assert np.allclose(q.sum(axis=1),1.,rtol=0,atol=1e-12)
 decisions={int(x//100):(float(v),float(z)) for x,v,z in zip(t,b,p)};started=time.monotonic();r=replay(grid,decisions,cutoff,start_slot=lo//100,end_boundary_price=None,decimal_direction=decimal_direction,grid_origin_ms=0,guard_end_slot=guard_end//100)
 if not r['complete']:raise RuntimeError('unresolved path '+str((fold,seed,arm,r.get('reason'),r.get('error'))))
 r,tr=engine.enrich(r,t,b,p,groups,grid,cutoff,lo,hi,guard_end,fold,seed,'10',arm,pilot,started);r.update(mode='phase3b',cell='phase3b',breakout_mode='calibrated',direction_mode='raw',group_definition='number of four original frozen expert probabilities strictly above 0.5')
 receipt=verify_account(r,tr,grid,cutoff,decimal_direction)
 if receipt['status']!='pass':raise ValueError('independent accounting failure')
 return r,tr
