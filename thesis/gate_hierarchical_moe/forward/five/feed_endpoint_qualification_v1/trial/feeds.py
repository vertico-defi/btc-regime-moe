"""Public BTC_USDT L1 adapters. An invalid delta invalidates the complete book."""
from decimal import Decimal
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
PROJECT=HERE.parents[2]
sys.path.append(str(PROJECT/'experiments/gate_moe_forward_expanded/src'))
from book import parse_book

CHANNEL={'B':'spot.order_book','C':'spot.book_ticker','D':'spot.obu'}
PAYLOAD={'B':['BTC_USDT','5','100ms'],'C':['BTC_USDT'],'D':['ob.BTC_USDT.50']}
class Invalid(ValueError):pass
def need(test,reason):
    if not test:raise Invalid(reason)

class Adapter:
    def __init__(self,key):
        self.key=key
        self.last=None
        self.depth=None
    def accept(self,msg,received):
        need(isinstance(msg,dict),'non-object message')
        need(not msg.get('error'),'exchange error '+str(msg.get('error',''))[:100])
        if msg.get('event')=='subscribe':
            need(msg.get('result',{}).get('status')=='success','subscription rejected')
            return 'subscribed',None
        if msg.get('channel')!=CHANNEL[self.key] or msg.get('event')!='update':
            return 'non-book',None
        d=msg['result']
        if self.key=='B':
            book=parse_book(msg,received)
        else:
            ticker=self.key=='C'
            need(d['s']==PAYLOAD[self.key][0],'wrong symbol')
            stamp,uid=d['t'],d['u']
            need(type(stamp) is int and stamp>0 and type(uid) is int and uid>=0,'invalid time or id')
            need(0<=received-stamp<=2000,'future or stale source')
            if ticker:bid,bq,ask,aq=[d[k] for k in ('b','B','a','A')]
            else:
                full=d.get('full',False)
                need(type(full) is bool,'invalid snapshot flag')
                if not full:
                    need(self.depth is not None and self.last is not None,'delta before snapshot')
                    need(type(d['U']) is int and d['U']==self.last[1]+1 and uid>=d['U'],'discontinuous depth sequence')
                depth=({}, {}) if full else tuple(v.copy() for v in self.depth)
                for side,field in zip(depth,('b','a')):
                    need(not full or field in d,'incomplete depth snapshot')
                    for p,q in d.get(field,[]):
                        p,q=Decimal(p),Decimal(q)
                        need(p.is_finite() and q.is_finite() and p>0 and q>=0,'invalid depth level')
                        if q==0:side.pop(p,None)
                        else:side[p]=q
                need(all(depth),'empty depth side')
                # Only advertised levels can establish a best price after removals.
                depth=({p:depth[0][p] for p in sorted(depth[0],reverse=True)[:50]},
                       {p:depth[1][p] for p in sorted(depth[1])[:50]})
                bid,ask=max(depth[0]),min(depth[1]);bq,aq=depth[0][bid],depth[1][ask]
            normalized=dict(channel='spot.order_book',event='update',result=dict(s='BTC_USDT',l=5,t=stamp,lastUpdateId=uid,
                bids=[[str(bid),str(bq)]],asks=[[str(ask),str(aq)]]))
            book=parse_book(normalized,received)
        key=(book['exchange_ms'],book['id'])
        if self.last==key:return 'duplicate',None
        if self.last:need(key[0]>=self.last[0] and key[1]>self.last[1],'backwards exchange clock or update id')
        if self.key=='D':self.depth=depth
        self.last=key
        return 'accepted',book
