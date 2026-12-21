"""Joint mixture of conditional directional probabilities, NumPy reference."""
import numpy as np

def aggregate(b, trend, mean_reversion, weights, allocation):
    b,trend,mean_reversion,weights,allocation=map(lambda x:np.asarray(x,dtype=np.float64),(b,trend,mean_reversion,weights,allocation))
    if b.ndim!=2 or trend.shape!=b.shape or mean_reversion.shape!=b.shape or weights.shape!=b.shape or allocation.shape!=(len(b),1):
        raise ValueError('incompatible mixture dimensions')
    for x in (b,trend,mean_reversion,weights,allocation):
        if not np.all(np.isfinite(x)) or np.any((x<0)|(x>1)): raise ValueError('invalid probability')
    if not np.allclose(weights.sum(axis=1),1,atol=1e-12,rtol=0):raise ValueError('weights must sum to one per row')
    d=allocation*trend+(1-allocation)*mean_reversion
    p=np.stack((weights*b*d,weights*b*(1-d),weights*(1-b)),axis=-1).sum(axis=1)
    hit=p[:,:1]+p[:,1:2]
    conditional=np.divide(p[:,:1],hit,out=np.full_like(hit,np.nan),where=hit>0)
    return p,hit,conditional
