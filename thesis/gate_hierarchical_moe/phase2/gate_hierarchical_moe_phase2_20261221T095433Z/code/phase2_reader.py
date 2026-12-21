"""Strict Phase 2 result reload; binds policy, inputs and accounting."""
from pathlib import Path
import numpy as np
import engine
from verify import verify_account

def read_phase2(dest,key,fingerprint,*,pilot,lo,hi,guard_end,t,b,p,groups,grid,cutoff,decimal_direction):
    dest=Path(dest)
    def require(ok,field):
        if not ok:raise ValueError('Phase 2 result failed verification / '+field)
    marker=engine.get(dest/'COMMIT.json');account=dest/'COMPLETE.json';trace=dest/'decision_trace.npz'
    require(bool(fingerprint) and marker['input_hash']==fingerprint,'input hash')
    require(marker['account_sha256']==engine.sha(account),'account hash')
    r=engine.get(account);require(r['frozen_sha256']==fingerprint and r['complete'] is True,'completion')
    require(r['trace_sha256']==engine.sha(trace),'trace hash')
    require((r['fold'],r['seed'],r['arm'])==tuple(key),'key');require(r['pilot'] is bool(pilot),'pilot flag')
    require((r['start'],r['end'],r['guard_end'])==(lo,hi,guard_end),'time')
    require((r['cell'],r['mode'],r['breakout_mode'],r['direction_mode'])==('phase2','phase2','calibrated','raw'),'policy')
    tr=engine.load(trace)
    for name,value in (('timestamp',t),('B',b),('direction',p),('group',groups)):require(np.array_equal(tr[name],value),name)
    receipt=verify_account(r,tr,grid,cutoff,decimal_direction);require(receipt['status']=='pass','accounting')
    return r,tr,receipt
