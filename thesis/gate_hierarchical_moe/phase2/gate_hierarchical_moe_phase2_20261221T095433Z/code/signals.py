"""Phase 2 causal endpoint features and constrained scalar forecasts."""
import numpy as np
from scipy.optimize import brentq, minimize_scalar
from scipy.special import expit
EPS=1e-8

def endpoint_features(log_mid):
    """Return float64 features for exactly 31 chronological log-mid endpoints."""
    x=np.asarray(log_mid,dtype=np.float64)
    if x.ndim!=2 or x.shape[1]!=31 or not np.isfinite(x).all():
        raise ValueError('expected finite [N,31] log midpoints')
    r=np.diff(x,axis=1);v=np.maximum(np.std(r,axis=1,ddof=0),EPS)
    mu=x[:,:-1].mean(axis=1);s=np.maximum(x[:,:-1].std(axis=1,ddof=0),EPS)
    T=(x[:,-1]-x[:,-6])/(np.sqrt(5)*v);Z=(x[:,-1]-mu)/s
    Zprev=(x[:,-2]-mu)/s;J=r[:,-1]/v
    active=(np.abs(Zprev)>=1)&(Zprev*Z>0)&(np.abs(Z)<np.abs(Zprev))
    R=np.where(active,-Z,0.0);D=T*Z>0
    return {'v':v,'mu':mu,'s':s,'T':T,'Z':Z,'Zprev':Zprev,'J':J,'I':active,'R':R,'D':D}

def fit_nonnegative_gain(x,y,penalty=1e-6):
    x=np.asarray(x,dtype=np.float64);y=np.asarray(y,dtype=np.float64)
    if x.ndim!=1 or x.shape!=y.shape or not len(x) or not np.isfinite(x).all() or not np.isin(y,[0.,1.]).all() or penalty<=0:
        raise ValueError('finite scalar features and binary labels required')
    def grad(g): return float(np.mean((expit(g*x)-y)*x)+penalty*g)
    d0=grad(0.)
    if d0>=0: return {'gain':0.,'derivative_at_zero':d0,'derivative_at_gain':d0,'boundary':True,'second_method_difference':0.}
    upper=1.
    while grad(upper)<0:
        upper*=2
        if not np.isfinite(upper):raise ArithmeticError('unable to bracket scalar gain')
    gain=brentq(grad,0.,upper,xtol=1e-13,rtol=1e-14)
    def loss(g):return float(np.mean(np.logaddexp(0.,g*x)-y*g*x)+.5*penalty*g*g)
    check=minimize_scalar(loss,bounds=(0.,upper),method='bounded',options={'xatol':1e-12})
    if not check.success or abs(grad(gain))>1e-9 or abs(gain-check.x)>1e-4*max(1.,gain):raise ArithmeticError('scalar convergence check failed')
    return {'gain':float(gain),'derivative_at_zero':d0,'derivative_at_gain':grad(gain),'boundary':False,'second_method_difference':float(abs(gain-check.x))}

def probabilities(x,gain):
    if not np.isfinite(gain) or gain<0:raise ValueError('gain must be finite and nonnegative')
    return expit(np.asarray(x,dtype=np.float64)*gain)

def joint(b,p):
    b=np.asarray(b,dtype=np.float64);p=np.asarray(p,dtype=np.float64)
    if b.shape!=p.shape or not np.isfinite(b).all() or not np.isfinite(p).all() or ((b<0)|(b>1)|(p<0)|(p>1)).any():raise ValueError('invalid probabilities')
    return np.stack((b*p,b*(1-p),1-b),axis=-1)
