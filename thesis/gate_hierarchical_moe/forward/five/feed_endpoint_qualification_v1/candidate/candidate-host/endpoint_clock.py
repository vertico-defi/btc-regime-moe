"""One session of endpoint inference. Economic marks are supplied only by the accounting caller."""
import json,math
from collections import deque
from decimal import Decimal
import numpy as np
from features import original
from features4a import price_features,book_features
from signals6a import signals
VERSION='exact-endpoints-l1-v1'

def feature_row(t,window,mean,std):
    prices=np.asarray([float(q['mid']) for _,q in window])
    f=original(prices)
    h=np.r_[(np.array([f['log_v'],abs(f['T']),abs(f['Z'])])-mean)/np.maximum(std,1e-8),f['I'],f['D']]
    x=np.r_[f['T'],f['Z'],f['J'],f['R'],h];u=price_features(np.log(prices))
    def level(q):return tuple(float(q[k]) for k in ('bid','bid_size','ask','ask_size'))
    l=book_features(level(window[-1][1]),level(window[-2][1]))
    return dict(timestamp_ms=t,original=f,X0=x,price_extra=u,L1=l,signals=signals(x[None,:],u[None,:],l[None,:])[0],
                hmm_emission=np.asarray([f['log_v'],u[1]]))

class EndpointClock:
    def __init__(self,mean,std,db,session):
        from continuity import FeatureClock
        self.strict_clock=FeatureClock(mean,std,db,session)
        db.execute('update continuity_sessions set version=? where session=?',(VERSION,session));db.commit()
        self.mean,self.std=np.asarray(mean),np.asarray(std)
        self.window=deque(maxlen=31);self.frames={};self.last=None;self.session=session
        self.generation=None;self.origin=None;self.strict=0;self.provenance=None
    def endpoint(self,t,frame):
        if self.window and self.window[-1][0]!=t-60000:self.window.clear()
        q=frame[1] if frame else None
        if q:
            if not (type(q['receive_ms']) is int and type(q['exchange_ms']) is int and
                    q['exchange_ms']<=q['receive_ms']<=t<=q['exchange_ms']+2000 and
                    0<Decimal(q['bid'])<Decimal(q['ask']) and Decimal(q['mid'])==(Decimal(q['bid'])+Decimal(q['ask']))/2):
                raise ValueError('invalid endpoint provenance')
        self.window.append((t,q))
    def tick(self,t,execution):
        if self.last is not None and t<=self.last:raise ValueError('regressed clock')
        # The inherited clock retains strict scientific diagnostics and accounts
        # for individual feature-only recoveries. It never sets an execution price.
        self.strict_clock.frames=dict(self.frames)
        self.strict_clock.tick(t,execution)
        self.strict=self.strict_clock.strict;self.origin=self.strict_clock.origin
        previous=self.last;self.last=t;self.provenance=None
        frames=self.frames;self.frames={}
        for slot,frame in sorted(frames.items()):
            if (previous is not None and slot<=previous) or slot>t:raise ValueError('invalid source interval')
            gen=frame[0][0]
            if self.generation!=gen:self.window.clear();self.generation=gen
            if slot%60000==0:self.endpoint(slot,frame)
        if t%60000:return None
        if t not in frames:self.endpoint(t,None)
        if len(self.window)!=31 or any(q is None for _,q in self.window):return None
        q=self.window[-1][1]
        self.provenance=dict(first=self.window[0][0],last=t,exchange=q['exchange_ms'],received=q['receive_ms'],book_id=q['id'],
                             max_age_ms=max(ts-b['exchange_ms'] for ts,b in self.window),
                             feature_carried=sum(b['receive_ms']<=ts-100 for ts,b in self.window))
        return feature_row(t,self.window,self.mean,self.std)
