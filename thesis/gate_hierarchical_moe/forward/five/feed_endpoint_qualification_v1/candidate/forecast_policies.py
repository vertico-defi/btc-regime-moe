"""Model-specific causal forecast clocks over immutable, timestamped L1 evidence."""
from collections import deque
from copy import copy,deepcopy
from decimal import Decimal
from pathlib import Path
import math,sys
BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'eligibility24_20261231'))
from common import paths,ordinary
paths()
from compare import minimal_replay
AGES={'E':2000,'S':2000,'F3':3000,'F5':5000,'F10':10000}
class Policy:
    def __init__(self,name,model):
        self.name=name;self.model=copy(model);self.model.hmm=deepcopy(model.hmm)
        self.window=deque(maxlen=31);self.previous=None;self.session=None
    def step(self,session,t,book,strict,*,forecast=True):
        if t%60000 or self.previous is not None and t<=self.previous:raise ValueError('invalid origin order')
        if self.session!=session:
            self.window.clear();self.model.hmm.q=self.model.hmm.t=None;self.session=session
        if self.previous is not None and t!=self.previous+60000:self.window.clear()
        self.previous=t;price=level=None;age=None
        if book is not None:
            x,r=book['exchange_ms'],book['receive_ms']
            if not (type(x) is int and type(r) is int and x<=r<=t):raise ValueError('noncausal endpoint')
            age=t-x
            if age<=AGES[self.name]:
                bid,ask=Decimal(book['bid']),Decimal(book['ask'])
                if not 0<bid<ask or Decimal(book['mid'])!=(bid+ask)/2:raise ValueError('invalid midpoint')
                price=float(book['mid'])
                if book.get('bid_size') is not None and book.get('ask_size') is not None:
                    level=tuple(float(book[k]) for k in ('bid','bid_size','ask','ask_size'))
                    if not all(math.isfinite(v) and v>0 for v in level):raise ValueError('invalid L1')
        self.window.append((t,price,level))
        output=dict(predictions={},age_ms=age,carried=bool(book and book['receive_ms']<t-99 and price is not None),
                    beyond_execution_freshness=price is not None and age>2000)
        if not forecast or (self.name=='S' and not strict):return output
        if len(self.window)!=31 or any(p is None for _,p,_ in self.window):return output
        ends={ts:(p,l,session) for ts,p,l in self.window}
        can_reg=all(self.window[i][2] is not None for i in (-1,-2))
        pred,state,reset=minimal_replay([t],ends,{t},{t} if can_reg else set(),self.model)[t]
        import numpy as np
        self.model.hmm.q=np.array(state);self.model.hmm.t=t
        output.update(predictions=ordinary(pred),state=state,reset=reset)
        return output
