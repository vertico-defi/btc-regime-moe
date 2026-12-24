"""Physically bounded historical midpoint reader for 100 ms replay grids."""
import hashlib,json,os
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
from inputs4a import EX
BASE=1625097600000
STOP=1767225600000

class Grid:
 def __init__(self):
  p1=EX/'gate_hierarchical_moe';manifest=p1/'RUN_MANIFEST.json';hashes=p1/'data/midpoint_hashes.json'
  def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
  if sha(manifest)!='f332fe6bb95e30f32314eaf6e15e6790a3883d88ef8574e8710ac0c361b062bf' or sha(hashes)!=json.loads(manifest.read_text())['files']['data/midpoint_hashes.json']:raise ValueError('midpoint manifest mismatch')
  self.months=json.loads(hashes.read_text())['months'];self.path=EX.parent/'studies/gate_midpoint_05pct/cache/midpoint_100ms.dat';self.verified={}
 def _identity(self):
  st=self.path.stat();return (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
 def read(self,lo,end):
  if not (BASE<=lo<end<=STOP and (lo-BASE)%100==0 and (end-lo)%100==0):raise ValueError('out-of-bound historical grid request')
  ident=self._identity();first=datetime.fromtimestamp(lo/1000,timezone.utc).strftime('%Y-%m');last=datetime.fromtimestamp((end-1)/1000,timezone.utc).strftime('%Y-%m');offset=0
  with self.path.open('rb',buffering=0) as f:
   for month,item in self.months.items():
    if month>'2025-12':break
    size=int(item['bytes'])
    if first<=month<=last and self.verified.get(month)!=ident:
     if offset+size>(STOP-BASE)//100*8:raise ValueError('midpoint hash would cross reserved boundary')
     f.seek(offset);left=size;h=hashlib.sha256()
     while left:
      b=f.read(min(4194304,left))
      if not b:raise ValueError('truncated midpoint month')
      h.update(b);left-=len(b)
     if h.hexdigest()!=item['sha256']:raise ValueError('midpoint hash mismatch '+month)
     self.verified[month]=ident
    offset+=size
   # A byte-bounded unbuffered read avoids mapping a file page containing 2026 data.
   f.seek((lo-BASE)//100*8);n=(end-lo)//100;out=np.empty(n,dtype='<f8');view=memoryview(out).cast('B');done=0
   while done<len(view):
    block=f.read(min(4194304,len(view)-done))
    if not block:raise ValueError('truncated midpoint request')
    view[done:done+len(block)]=block;done+=len(block)
  if self._identity()!=ident:raise ValueError('midpoint source changed during read')
  return out
