"""Phase 4A policy adapter to the authenticated Phase 3D replay engine."""
import numpy as np
import replay3d

STOP=1767225600000

def calls(t,b,p,eligible,cutoff,lo,end,guard_end=None):
 if guard_end is None:guard_end=end
 t=np.asarray(t);b=np.asarray(b,dtype=np.float64);p=np.asarray(p,dtype=np.float64);eligible=np.asarray(eligible)
 if t.ndim!=1 or t.dtype!=np.int64 or any(v.shape!=t.shape for v in (b,p,eligible)) or eligible.dtype!=bool or not 0<=lo<end<=guard_end<=STOP or np.any(np.diff(t)<=0) or np.any((t<lo)|(t>=end)):
  raise ValueError('invalid common-clock replay inputs')
 if not np.isfinite(b).all() or not np.isfinite(p).all() or np.any((b<0)|(b>1)|(p<0)|(p>1)) or not 0<=cutoff<=1:raise ValueError('invalid probability or threshold')
 permitted=eligible&(t+600200<guard_end)&(b>=cutoff)
 return np.where(permitted, (p>=.55).astype(np.int8)-(p<=.45).astype(np.int8), 0).astype(np.int8)

def account(t,b,p,eligible,native,screen,lo,end,reader,exact,arm,*,guard_end=None,group=None,control=None):
 if guard_end is None:guard_end=end
 if screen not in ('native','p20') or arm not in ('F','A','N'):raise ValueError('invalid registered policy')
 cutoff=native if screen=='native' else .20
 actions=calls(t,b,p,eligible,cutoff,lo,end,guard_end=guard_end)
 c={'t':np.asarray(t,dtype=np.int64),'B':np.asarray(b),'ps':{arm:np.asarray(p)},'lo':lo,'end':guard_end}
 if group is not None:c['group']=np.asarray(group)
 return replay3d.account(c,reader,exact,lo,end,actions,guard_end=guard_end,arm=arm,control=control)
