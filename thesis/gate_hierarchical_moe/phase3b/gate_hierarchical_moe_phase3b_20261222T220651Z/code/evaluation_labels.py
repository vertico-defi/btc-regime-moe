"""Bounded purged E scoring labels, separate from forecasts and execution.

This module defines a reader only. Call it after protocol freeze and completed
accounts; it never changes the eligible clock or submits trading instructions.
"""
import io
from pathlib import Path
import numpy as np,pandas as pd
from clock import supervised_mask,STOP
from inputs_f_reference import Prefix
from preflight import A,BASE,STEP,prefix
from functools import lru_cache

@lru_cache(maxsize=1)
def _verify_source():
 return prefix("phase0_corrected.csv")

def labels_for_purged(timestamps,lo,hi):
 t=np.asarray(timestamps)
 if t.ndim!=1 or t.dtype!=np.int64 or not len(t) or not np.all(np.diff(t)>0) or hi>STOP:raise ValueError('invalid E clock or boundary')
 # The horizon/end mask is fixed without touching outcome columns.
 keep=supervised_mask(t,lo,hi);selected=t[keep];observed=np.zeros(len(selected),dtype=bool);outcome=np.full(len(selected),-1,dtype=np.int8);seen=np.zeros(len(selected),dtype=bool)
 if not len(selected):return keep,observed,outcome
 source=A/'data/phase0_corrected.csv';before=source.stat();_verify_source();after=source.stat()
 if (before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_ino,after.st_size,after.st_mtime_ns):raise ValueError('label source changed during verification')
 # Prefix ends at the E boundary itself, never after it (including 2026).
 lines=(hi-BASE)//STEP+1
 with source.open('rb',buffering=0) as f:
  bounded=Prefix(f,lines)
  with io.BufferedReader(bounded,buffer_size=262144) as stream:
   for frame in pd.read_csv(stream,usecols=['decision_utc_ms','label_observed','outcome'],chunksize=50000):
    ts=frame['decision_utc_ms'].to_numpy(dtype=np.int64);pos=np.searchsorted(selected,ts);safe=np.minimum(pos,len(selected)-1);eligible=(pos<len(selected))&(selected[safe]==ts)
    if not eligible.any():continue
    subset=frame.loc[eligible];p=pos[eligible]
    if seen[p].any():raise ValueError('duplicate label timestamp')
    seen[p]=True;flag=subset['label_observed'].to_numpy()
    if not np.isin(flag,[0,1]).all():raise ValueError('invalid observation flag')
    flag=flag.astype(bool);observed[p]=flag
    if flag.any():
     values=subset.loc[flag,'outcome'].to_numpy()
     if not np.isin(values,[0,1,2]).all():raise ValueError('invalid observed outcome')
     outcome[p[flag]]=values.astype(np.int8)
  if bounded.left!=0:raise ValueError('truncated source prefix')
 after=source.stat()
 if (before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_ino,after.st_size,after.st_mtime_ns) or not seen.all():raise ValueError('source changed or scoring labels missing')
 return keep,observed,outcome
