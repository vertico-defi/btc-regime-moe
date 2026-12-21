"""Phase 2 array adapter around the unchanged Phase 1F simulator and verifier."""
import time
import numpy as np
import engine
from simulator import replay
from verify import verify_account
from decision_stream import verify_joint

def replay_arrays(fold,seed,arm,t,b,p,groups,grid,cutoff,lo,hi,guard_end,decimal_direction,pilot=False):
    t=np.asarray(t,dtype=np.int64);b=np.asarray(b,dtype=np.float64);p=np.asarray(p,dtype=np.float64);groups=np.asarray(groups,dtype=np.int8)
    if not(len(t)>0 and t.shape==b.shape==p.shape==groups.shape and np.all(np.diff(t)>0) and np.all(t%60000==0) and t[0]>=lo and t[-1]<hi and lo<hi<=guard_end<=engine.END and len(grid)==(hi-lo)//100 and 0<cutoff<1):raise ValueError('invalid replay clock, grid or threshold')
    if not np.isin(groups,range(5)).all():raise ValueError('invalid group labels')
    verify_joint(b,p)
    decisions={int(x//100):(float(v),float(q)) for x,v,q in zip(t,b,p)};started=time.monotonic()
    r=replay(grid,decisions,cutoff,start_slot=lo//100,end_boundary_price=None,decimal_direction=decimal_direction,grid_origin_ms=0,guard_end_slot=guard_end//100)
    if not r['complete']:raise RuntimeError('unresolved path '+str((fold,seed,arm,r.get('reason'),r.get('error'))))
    # Reuse 1F accounting/enrichment; replace its cache-mode labels immediately.
    r,tr=engine.enrich(r,t,b,p,groups,grid,cutoff,lo,hi,guard_end,fold,seed,'11',arm,pilot,started)
    r.update(mode='phase2',cell='phase2',breakout_mode='calibrated',direction_mode='raw',group_definition={'0':'inactive','1':'active disagreement','2':'active agreement','3':'active tie','4':'reserved'})
    verify_account(r,tr,grid,cutoff,decimal_direction)
    return r,tr
