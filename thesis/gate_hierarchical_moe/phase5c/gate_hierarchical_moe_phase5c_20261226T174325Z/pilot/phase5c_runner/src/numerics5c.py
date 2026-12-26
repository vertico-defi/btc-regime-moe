"""Pure frozen E5-neutral intervention and registered paired statistics."""
import numpy as np

STOP=1767225600000
POLICIES=('E1','K6N','K6')
YEARS=(365,366,365)
CONTRASTS=(('I',2,1),('M',1,0),('T',2,0))

def probabilities(experts, weights, breakout, archived):
    f=np.asarray(experts);w=np.asarray(weights);b=np.asarray(breakout);p=np.asarray(archived)
    if f.dtype!=np.float64 or f.ndim!=2 or f.shape[1]!=6 or w.dtype!=np.float64 or w.shape!=(6,) or b.dtype!=np.float64 or b.shape!=(len(f),) or p.dtype!=np.float64 or p.shape!=b.shape:raise ValueError('invalid forecast axes or dtype')
    if not all(np.isfinite(v).all() for v in (f,w,b,p)) or np.any((f<0)|(f>1)) or np.any((b<0)|(b>1)) or np.any(w<0) or abs(float(w.sum())-1)>1e-12:raise ValueError('invalid probabilities or weights')
    k=np.sum(f*w,axis=1);k[np.all(f==.5,axis=1)]=.5
    if not np.array_equal(k,p):raise ValueError('archived K6 reconstruction is not exact')
    neutral=f.copy();neutral[:,4]=.5;n=np.sum(neutral*w,axis=1);n[np.all(neutral==.5,axis=1)]=.5
    expected=w[4]*(f[:,4]-.5)
    if not np.allclose(k-n,expected,rtol=0,atol=8*np.finfo(float).eps):raise ArithmeticError('E5 substitution identity')
    out=np.column_stack((f[:,0],n,k));joint=np.stack((b[:,None]*out,b[:,None]*(1-out),np.broadcast_to((1-b)[:,None],out.shape)),axis=-1)
    if not np.isfinite(joint).all() or np.any((joint<0)|(joint>1)) or not np.allclose(joint.sum(axis=-1),1,rtol=0,atol=1e-12):raise ArithmeticError('joint distribution')
    return out,joint

def calls(timestamp, breakout, direction, end):
    t=np.asarray(timestamp);b=np.asarray(breakout);p=np.asarray(direction)
    if t.dtype!=np.int64 or t.ndim!=1 or np.any(np.diff(t)<=0) or np.any(t>=STOP) or end>STOP or b.shape!=t.shape or p.shape!=t.shape or not np.isfinite(b).all() or not np.isfinite(p).all():raise ValueError('invalid historical decision clock')
    eligible=(t+600200<end)&(b>=.2)
    return np.where(eligible & (p>=.55),1,np.where(eligible & (p<=.45),-1,0)).astype(np.int8)

def bootstrap_indices(rng,length):
    if length not in (7,3,14):raise ValueError('unregistered block length')
    chunks=[];offset=0
    for n in YEARS:
        starts=rng.integers(0,n-length+1,size=(100,(n+length-1)//length))
        chunks.append((starts[...,None]+np.arange(length)).reshape(100,-1)[:,:n]+offset);offset+=n
    return np.concatenate(chunks,axis=1)

def _sharpe(x):
    sd=np.std(x,axis=1,ddof=1); mean=np.mean(x,axis=1)
    with np.errstate(divide='ignore',invalid='ignore'):value=np.sqrt(365.)*mean/sd
    return np.where((sd>0)&(np.ptp(x,axis=1)>0)&np.isfinite(value),value,np.nan)

def inference(daily, loss_sums, counts, guard=lambda:True):
    d=np.asarray(daily);s=np.asarray(loss_sums);c=np.asarray(counts)
    if d.shape!=(1096,3,3) or s.shape!=d.shape or c.shape!=(1096,3) or d.dtype!=np.float64 or s.dtype!=np.float64 or not np.isfinite(d).all() or not np.isfinite(s).all() or np.any(d<=-1) or np.any(c<0) or not np.all(c==np.floor(c)):raise ValueError('invalid inference inputs')
    results=[]
    for L in (7,3,14):
        rng=np.random.default_rng(20261219);draws={(window,metric,name):[] for window in ('linked','2025') for metric in ('sharpe','log_loss') for name,_,_ in CONTRASTS}
        for _ in range(50):
            if not guard():raise RuntimeError('lost resource guard')
            idx=bootstrap_indices(rng,L)
            for window,ix in (('linked',idx),('2025',idx[:,731:])):
                sh=_sharpe(d[ix]); den=c[ix].sum(axis=1); sums=s[ix].sum(axis=1)
                with np.errstate(divide='ignore',invalid='ignore'):ll=np.where(den[:,:,None]>0,sums/den[:,:,None],np.nan)
                for name,left,right in CONTRASTS:
                    for metric,v in (('sharpe',sh),('log_loss',ll)):
                        delta=v[:,:,left]-v[:,:,right];valid=np.isfinite(delta).all(axis=1);draws[(window,metric,name)].extend(np.where(valid,np.mean(delta,axis=1),np.nan).tolist())
        for window,sl in (('linked',slice(None)),('2025',slice(731,None))):
            sh=_sharpe(d[None,sl]);den=c[sl].sum(axis=0);sums=s[sl].sum(axis=0)
            with np.errstate(divide='ignore',invalid='ignore'):ll=np.where(den[:,None]>0,sums/den[:,None],np.nan)[None,:,:]
            for metric,v in (('sharpe',sh),('log_loss',ll)):
                points={}
                for name,left,right in CONTRASTS:
                    q=v[0,:,left]-v[0,:,right];points[name]=float(q.mean()) if np.isfinite(q).all() else None
                    arr=np.asarray(draws[(window,metric,name)]);finite=arr[np.isfinite(arr)]
                    results.append({'window':window,'metric':metric,'contrast':name,'block_days':L,'estimate':points[name],'lower':float(np.quantile(finite,.025)) if len(finite) else None,'upper':float(np.quantile(finite,.975)) if len(finite) else None,'attempted':5000,'defined':int(len(finite)),'undefined':int(5000-len(finite)),'undefined_reason':None if len(finite)==5000 else 'at least one seed has zero variance or no scored hits'})
                if all(points[n] is not None for n in ('I','M','T')) and abs(points['T']-points['I']-points['M'])>1e-10:raise ArithmeticError('contrast decomposition')
                a,b,z=(np.asarray(draws[(window,metric,n)]) for n in ('I','M','T'));valid=np.isfinite(a)&np.isfinite(b)&np.isfinite(z)
                if np.any(np.abs(z[valid]-a[valid]-b[valid])>1e-10):raise ArithmeticError('bootstrap decomposition')
    if len(results)!=36:raise ArithmeticError('interval inventory')
    return results
