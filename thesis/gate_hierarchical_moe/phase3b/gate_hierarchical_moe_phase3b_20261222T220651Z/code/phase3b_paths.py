"""Atomic Phase 3B annual-account unit with verified reload and quarantine.

This component is not a full Phase 3B launcher and never selects a dataset.
"""
from datetime import datetime,timezone
from pathlib import Path
import os,uuid
import numpy as np
import engine
from phase3b_reader import read_phase3b
from phase3b_replay_adapter import replay_arrays

def run_account(dest,key,fingerprint,*,pilot,lo,hi,guard_end,t,b,p,groups,grid,cutoff,decimal_direction,interrupt_after_trace=False):
    dest=Path(dest);key=tuple(key)
    if len(key)!=3 or not fingerprint:raise ValueError('key and frozen input fingerprint required')
    args=dict(pilot=pilot,lo=lo,hi=hi,guard_end=guard_end,t=t,b=b,p=p,groups=groups,grid=grid,cutoff=cutoff,decimal_direction=decimal_direction)
    if (dest/'COMMIT.json').is_file():
        r,tr,receipt=read_phase3b(dest,key,fingerprint,**args)
        return r,tr,receipt,True
    if dest.exists() and any(dest.iterdir()):
        quarantine=dest.parent/'quarantine';quarantine.mkdir(parents=True,exist_ok=True)
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');prior=quarantine/(dest.name+'_'+stamp+'_'+uuid.uuid4().hex)
        os.replace(dest,prior)
    dest.mkdir(parents=True,exist_ok=True)
    r,tr=replay_arrays(*key,t,b,p,groups,grid,cutoff,lo,hi,guard_end,decimal_direction,pilot=pilot)
    if interrupt_after_trace:
        np.savez_compressed(dest/'decision_trace.npz',**tr)
        (dest/'COMPLETE.json.tmp').write_text('{"uncommitted":')
        raise InterruptedError('deliberate interruption before atomic commit')
    engine.save(dest,r,tr,fingerprint)
    r,tr,receipt=read_phase3b(dest,key,fingerprint,**args)
    return r,tr,receipt,False
