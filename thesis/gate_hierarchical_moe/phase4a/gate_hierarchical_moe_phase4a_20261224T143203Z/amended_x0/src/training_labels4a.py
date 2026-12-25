"""Physically bounded training-only label reader, independent of E scoring."""
import hashlib,io
from pathlib import Path
import numpy as np
import pandas as pd
from inputs4a import EX
BASE=1625097600000
STOP=1767225600000
STEP=60000
PURGE=600200
class Prefix(io.RawIOBase):
 def __init__(self,source,lines):
  self.source=source;self.left=lines;self.digest=hashlib.sha256();self.size=0
 def readable(self):return True
 def readinto(self,dest):
  if not self.left:return 0
  data=self.source.read(min(len(dest),self.left));self.left-=data.count(b'\n');self.digest.update(data);self.size+=len(data);dest[:len(data)]=data;return len(data)

def training_labels(timestamps,lo,hi,e_start):
 """Never decode a row at or beyond this fold's E start; E scoring is separate."""
 t=np.asarray(timestamps)
 if t.ndim!=1 or t.dtype!=np.int64 or not len(t) or not np.all(np.diff(t)>0):raise ValueError('bad timestamp keys')
 if not BASE<=lo<hi<=e_start<=STOP or (hi-BASE)%STEP:raise ValueError('unsafe training bounds')
 keep=(t>=lo)&(t+PURGE<hi);selected=t[keep];observed=np.zeros(len(selected),dtype=bool);outcome=np.full(len(selected),-1,dtype=np.int8);seen=np.zeros(len(selected),dtype=bool)
 if not len(selected):return {'timestamp':selected,'observed':observed,'outcome':outcome}
 source=EX/'gate_hierarchical_moe/data/phase0_corrected.csv';before=source.stat()
 # Stop before the final origin whose ten-minute outcome could cross hi.
 read_hi=BASE+((hi-PURGE-BASE+STEP-1)//STEP)*STEP
 if not BASE<=read_hi<=hi:raise ValueError('invalid physical prefix boundary')
 with source.open('rb',buffering=0) as raw:
  bound=Prefix(raw,(read_hi-BASE)//STEP+1)
  with io.BufferedReader(bound,buffer_size=262144) as stream:
   for frame in pd.read_csv(stream,usecols=['decision_utc_ms','label_observed','outcome'],chunksize=50000):
    ts=frame.decision_utc_ms.to_numpy(dtype=np.int64)
    if np.any(ts>=read_hi):raise ValueError('reader crossed training boundary')
    pos=np.searchsorted(selected,ts);safe=np.minimum(pos,len(selected)-1);match=(pos<len(selected))&(selected[safe]==ts)
    if not match.any():continue
    inds=pos[match]
    if seen[inds].any() or len(np.unique(inds))!=len(inds):raise ValueError('duplicate label key')
    seen[inds]=True;sub=frame.loc[match];flags=sub.label_observed.to_numpy()
    if not np.isin(flags,[0,1]).all():raise ValueError('invalid label observability')
    flags=flags.astype(bool);observed[inds]=flags
    values=sub.loc[flags,'outcome'].to_numpy()
    if not np.isin(values,[0,1,2]).all():raise ValueError('invalid label outcomes')
    outcome[inds[flags]]=values.astype(np.int8)
 if bound.left or not seen.all():raise ValueError('truncated source or missing label keys')
 after=source.stat()
 if (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns):raise ValueError('label source changed')
 return {'timestamp':selected,'observed':observed,'outcome':outcome,'prefix_sha256':bound.digest.hexdigest(),'prefix_bytes':bound.size}
