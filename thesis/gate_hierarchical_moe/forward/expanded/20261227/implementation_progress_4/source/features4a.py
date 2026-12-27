"""Frozen Phase 4A causal feature formulas; inputs must already be validated."""
import numpy as np

def price_features(log_midpoints):
    x=np.asarray(log_midpoints,dtype=np.float64)
    if x.shape != (31,) or not np.isfinite(x).all():
        raise ValueError('31 finite consecutive log midpoint endpoints required')
    r=np.diff(x); v=max(float(np.std(r)),1e-8)
    w=np.power(9/11,np.arange(30,dtype=np.float64))
    displacement=float(np.dot(w,x[-1]-x[1:][::-1])/w.sum())
    rms5=np.sqrt(np.mean(r[-5:]**2)); rms30=np.sqrt(np.mean(r**2))
    q=float(np.dot(r,r)); a=float(np.abs(r).sum())
    return np.array([(x[-1]-x[-1-k])/(np.sqrt(k)*v) for k in (2,10,30)]+[displacement/v,np.log(max(rms5,1e-8)/max(rms30,1e-8)),float(np.sum(r*np.abs(r)))/q if q else 0.,abs(float(r.sum()))/a if a else 0.,(x[-1]-x.max())/v])

def book_features(current, previous):
    def one(b):
        pb,qb,pa,qa=map(float,b)
        if not np.isfinite([pb,qb,pa,qa]).all() or min(pb,qb,pa,qa)<=0 or pa<=pb:
            raise ValueError('invalid level-one book')
        m=(pa+pb)/2; imb=(qb-qa)/(qb+qa); depth=np.log(m*(qb+qa)); spread=1e4*(pa-pb)/m
        micro=(pa*qb+pb*qa)/(qb+qa)
        return imb,depth,spread,1e4*(micro-m)/m
    i,v,s,o=one(current); pi,pv,ps,_=one(previous)
    return np.array([i,abs(i),v,s,o,i-pi,v-pv,s-ps])
