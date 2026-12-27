"""Conservative public BTC/USDT snapshot parser; no network or order API."""
from collections import deque
from decimal import Decimal, InvalidOperation

def parse_book(message, received_ms):
 if type(received_ms) is not int or received_ms <= 0:raise ValueError('invalid receive timestamp')
 if message.get('error'):raise ValueError('feed error')
 if message.get('channel')!='spot.order_book' or message.get('event')!='update':return None
 try:
  d=message['result'];stamp=d['t'];uid=d['lastUpdateId']
  if d['s']!='BTC_USDT' or str(d['l'])!='5' or type(stamp) is not int or stamp<=0 or type(uid) is not int or uid<0:raise ValueError('invalid instrument or identity')
  def side(levels,descending):
   if not isinstance(levels,list) or not 1<=len(levels)<=5:raise ValueError('missing side')
   out=[]
   for level in levels:
    if not isinstance(level,(list,tuple)) or len(level)!=2:raise ValueError('missing price or size')
    p,q=(Decimal(str(v)) for v in level)
    if not all(x.is_finite() and 0<x<Decimal('1e15') for x in (p,q)):raise ValueError('invalid price or size')
    out.append((p,q))
   if any((out[i][0]<=out[i+1][0] if descending else out[i][0]>=out[i+1][0]) for i in range(len(out)-1)):raise ValueError('unordered side')
   return out
  bids=side(d['bids'],True);asks=side(d['asks'],False);bid,bq=bids[0];ask,aq=asks[0]
  if bid>=ask:raise ValueError('crossed market')
  if stamp>received_ms or received_ms-stamp>2000:raise ValueError('future or stale source')
  return {'bid':str(bid),'bid_size':str(bq),'ask':str(ask),'ask_size':str(aq),'mid':str((bid+ask)/2),'exchange_ms':stamp,'receive_ms':received_ms,'id':uid}
 except (KeyError,TypeError,InvalidOperation) as e:raise ValueError('malformed public snapshot') from e

class Tape:
 def __init__(self):self.queue=deque();self.last=None;self.key=None;self.last_receive=None;self.rejected=0;self.duplicates=0
 def invalidate(self,t):self.queue.clear();self.last=None;self.key=None;self.queue.append((t,None))
 def accept(self,message,received_ms):
  if self.last_receive is not None and received_ms<self.last_receive:
   self.rejected+=1;self.invalidate(received_ms);raise ValueError('receive clock moved backward')
  self.last_receive=received_ms
  try:q=parse_book(message,received_ms)
  except ValueError:
   self.rejected+=1;self.invalidate(received_ms);raise
  if q is None:return False
  k=(q['exchange_ms'],q['id'])
  if self.key==k:self.duplicates+=1;return False
  if self.key is not None and (k[0]<self.key[0] or k[1]<=self.key[1]):
   self.rejected+=1;self.invalidate(received_ms);raise ValueError('backwards exchange clock or update id')
  self.key=k;self.queue.append((received_ms,q));return True
 def at(self,slot):
  if type(slot) is not int or slot%100:raise ValueError('invalid slot')
  while self.queue and self.queue[0][0]<=slot:self.last=self.queue.popleft()[1]
  q=self.last
  if q is None or not q['exchange_ms']<=q['receive_ms']<=slot or slot-q['exchange_ms']>2000:return None
  return q
