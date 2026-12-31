"""Causal endpoint scorer. No accounting objects, permissions or execution callbacks."""
from collections import deque
from decimal import Decimal
import copy
from common import ordinary,require
class Endpoint:
    def __init__(self,model):
        self.model=model;self.session=None;self.retired=set();self.last=None;self.window=deque(maxlen=31)
    def step(self,session,t,cap,book):
        import numpy as np
        from compare import minimal_replay,endpoint_row
        require(isinstance(session,str) and session and t%60000==0 and t*10**6<=cap<(t+100)*10**6,'invalid endpoint or late capture')
        if self.session!=session:
            require(session not in self.retired,'revisited closed writer session')
            self.retired.add(self.session);self.session=session;self.last=None;self.window.clear();self.model.hmm.t=self.model.hmm.q=None
        require(self.last is None or t>self.last,'duplicate or regressed origin')
        if self.last is not None and t!=self.last+60000:self.window.clear()
        self.last=t;price=pair=None
        if book is not None:
            require(book['exchange_ms']<=book['receive_ms']<=t and t-book['exchange_ms']<=2000,'stale or future endpoint')
            bid,ask=Decimal(book['bid']),Decimal(book['ask']);mid=(bid+ask)/2
            require(Decimal(0)<bid<ask and mid==Decimal(book['mid']) and int(book['id'])>=0,'invalid midpoint or identity')
            price=float(mid)
            if book.get('bid_size') is not None and book.get('ask_size') is not None:
                pair=tuple(float(book[k]) for k in ('bid','bid_size','ask','ask_size'))
                require(all(np.isfinite(v) and v>0 for v in pair),'invalid L1')
        self.window.append((t,price,pair,self.session))
        complete=len(self.window)==31 and all(row[1] is not None for row in self.window)
        l1=pair is not None and len(self.window)>=2 and self.window[-2][2] is not None
        row=dict(session=session,origin=t,price_window=complete,current_l1=pair is not None,previous_l1=len(self.window)>=2 and self.window[-2][2] is not None,predictions={})
        if not complete:return row
        ends={ts:(p,b,s) for ts,p,b,s in self.window}
        hmm=self.model.hmm
        prior=hmm.pi if hmm.t is None or t-hmm.t!=60000 else hmm.q@hmm.transition
        preds,q,reset=minimal_replay([t],ends,{t},{t} if l1 else set(),self.model)[t]
        hmm.q=np.array(q);hmm.t=t
        row.update(predictions=preds,state=q,prior=prior.tolist(),reset=reset)
        if l1:row['features']=endpoint_row(t,[x[1] for x in self.window],[pair,self.window[-2][2]],self.model)
        return ordinary(row)
