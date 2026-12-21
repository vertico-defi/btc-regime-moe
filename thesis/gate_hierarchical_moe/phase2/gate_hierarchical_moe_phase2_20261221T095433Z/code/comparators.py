"""Deterministic Phase 2 constant pooling and direct logistic benchmarks."""
import numpy as np
from scipy.optimize import minimize,minimize_scalar
from scipy.special import expit

def fit_constant(pt,pm,y):
    pt=np.asarray(pt,dtype=np.float64);pm=np.asarray(pm,dtype=np.float64);y=np.asarray(y,dtype=np.float64)
    if pt.ndim!=1 or not len(pt) or pt.shape!=pm.shape or pt.shape!=y.shape or not np.isfinite(pt).all() or not np.isfinite(pm).all() or not np.isin(y,[0.,1.]).all() or ((pt<0)|(pt>1)|(pm<0)|(pm>1)).any():raise ValueError('invalid fixed-head samples')
    diff=pt-pm
    if np.all(diff==0):return {'weight':.5,'identified':False,'reason':'identical expert probabilities'}
    eps=np.finfo(np.float64).eps
    def loss(a):
        p=pm+a*diff
        return float(-np.mean(y*np.log(np.clip(p,eps,1))+(1-y)*np.log1p(-np.clip(p,0,1-eps))))
    res=minimize_scalar(loss,bounds=(0.,1.),method='bounded',options={'xatol':1e-12,'maxiter':1000})
    if not res.success:raise ArithmeticError('constant gate optimisation failed')
    candidates=[(loss(0.),0.),(loss(1.),1.),(loss(res.x),float(res.x))];value,weight=min(candidates)
    return {'weight':weight,'identified':True,'loss':value,'boundary':weight in (0.,1.)}

def fit_direct(x,y,penalty=1e-4):
    x=np.asarray(x,dtype=np.float64);y=np.asarray(y,dtype=np.float64)
    if x.ndim!=2 or x.shape[1]!=9 or y.shape!=(len(x),) or not len(y) or not np.isfinite(x).all() or not np.isin(y,[0.,1.]).all() or len(np.unique(y))!=2 or penalty<=0:raise ValueError('direct model needs finite [N,9] inputs and two classes')
    mean=x.mean(axis=0);std=x.std(axis=0);constant=std==0;scale=std.copy();scale[constant]=1.;z=(x-mean)/scale;z[:,constant]=0
    def objective(w):
        logits=w[0]+z@w[1:];loss=np.mean(np.logaddexp(0.,logits)-y*logits)+.5*penalty*np.dot(w[1:],w[1:]);error=expit(logits)-y;grad=np.r_[error.mean(),z.T@error/len(y)+penalty*w[1:]]
        return float(loss),grad
    opt=minimize(objective,np.zeros(10),jac=True,method='L-BFGS-B',options={'maxiter':10000,'ftol':1e-14,'gtol':1e-9,'maxls':50})
    value,grad=objective(opt.x);delta=1e-5;numeric=np.array([(objective(opt.x+np.eye(10)[i]*delta)[0]-objective(opt.x-np.eye(10)[i]*delta)[0])/(2*delta) for i in range(10)]);err=float(np.max(np.abs(numeric-grad)))
    if not opt.success or np.max(np.abs(grad))>1e-5 or err>1e-7:raise ArithmeticError('direct logistic convergence or gradient check failed')
    return {'mean':mean,'scale':scale,'constant':constant,'coefficients':opt.x,'loss':value,'gradient_max':float(np.max(np.abs(grad))),'gradient_check_error':err}

def direct_predict(x,fit):
    x=np.asarray(x,dtype=np.float64)
    if x.ndim!=2 or x.shape[1]!=9 or not np.isfinite(x).all():raise ValueError('expected finite [N,9] inputs')
    z=(x-fit['mean'])/fit['scale'];z[:,fit['constant']]=0.;w=fit['coefficients'];return expit(w[0]+z@w[1:])
