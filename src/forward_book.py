"""Fail-closed OKX incremental-book reconstruction for the forward journal."""
class BookGap(ValueError):pass

class OKXBook:
 def __init__(self):self.invalidate()
 def invalidate(self):self.bids={};self.asks={};self.seq=None;self.timestamp_ms=None;self.received_ns=None
 def apply(self,action,data,received_ns):
  seq=int(data['seqId']);previous=int(data['prevSeqId'])
  if action=='snapshot':
   if previous!=-1:self.invalidate();raise BookGap('snapshot prevSeqId must be -1')
   self.bids={};self.asks={}
  elif action=='update':
   if self.seq is None or previous!=self.seq:self.invalidate();raise BookGap('missing snapshot or sequence gap')
  else:raise BookGap('unknown action')
  for side,book in [('bids',self.bids),('asks',self.asks)]:
   for level in data[side]:
    p=float(level[0]);q=float(level[1])
    if p<=0 or q<0:self.invalidate();raise BookGap('invalid level')
    if q==0:book.pop(p,None)
    else:book[p]=q
  self.seq=seq;self.timestamp_ms=int(data['ts']);self.received_ns=int(received_ns)
  bids=sorted(self.bids,reverse=True);asks=sorted(self.asks)
  if bids and asks and bids[0]>=asks[0]:self.invalidate();raise BookGap('crossed book')
 def top20(self):
  if self.seq is None or len(self.bids)<20 or len(self.asks)<20:raise BookGap('insufficient valid depth')
  bids=sorted(self.bids,reverse=True)[:20];asks=sorted(self.asks)[:20]
  return [(p,self.bids[p]) for p in bids],[(p,self.asks[p]) for p in asks]
