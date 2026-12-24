"""Frozen payoff-design math. The estimator never receives a trading account."""
import numpy as np
from archives3d import require

PENALTY = .01
def side(p):
    p=np.asarray(p,dtype=float)
    require(p.ndim==1 and np.all((0<=p)&(p<=1)), "direction domain")
    return (p>=.55).astype('i1')-(p<=.45).astype('i1')

def features(b,p):
    b,p=np.asarray(b,float),np.asarray(p,float)
    require(b.shape==p.shape and np.all((0<=b)&(b<=1)), "breakout input")
    m=2*np.where(side(p)>0,p,1-p)-1
    return np.column_stack((b,m,b*m))

def training(c,h,end):
    t,p=c['t'],c['ps']['F']
    k=side(p)
    want=(k!=0)&(t+600200<end)
    st=h['settled_ms']
    require(not np.any(want&(h['reason']=='skip')), "candidate targets missing")
    valid=want&(st>=t+100)&(st<end)
    require(np.all((~want)|valid|(h['reason']=='unsettled')),"invalid settlement")
    require(np.all(h['ret_long'][valid&(h['reason']=='cancel')]==0),"canceled payoff")
    return features(c['B'][valid],p[valid]),10000*(k[valid]*h['ret_long'][valid]),int(st[valid].max()),int((want&~valid).sum())

def fit(x,y):
    x,y=np.asarray(x,float), np.asarray(y,float)
    n=len(x)
    require(n>0 and x.shape==(n,3) and y.shape==(n,) and np.isfinite(x).all() and np.isfinite(y).all(),'invalid training rows')
    mu=x.mean(0)
    scale=x.std(0)
    active=scale>=1e-12
    z=(x-mu)/np.where(active,scale,1)*active
    z1=np.column_stack((np.ones(n),z))
    extra=np.diag([0]+[np.sqrt(n*PENALTY)]*3)
    sol,_,rank,sing=np.linalg.lstsq(np.vstack([z1,extra]),np.r_[y,np.zeros(4)],rcond=None)
    require(rank==4 and np.isfinite(sol).all(),'ill-conditioned fit')
    err=y-z1@sol
    model=dict(n=n,alpha=float(sol[0]),beta=sol[1:].tolist(),mean=mu.tolist(),scale=scale.tolist(),
       active=active.tolist(),xmin=x.min(0).tolist(),xmax=x.max(0).tolist(),y_mean=float(y.mean()),
       penalty=PENALTY,units='gross basis points per submission',x_sum=x.sum(0).tolist(),
       centered_ss=((x-mu)**2).sum(0).tolist(),xtx=(z1.T@z1).tolist(),xty=(z1.T@y).tolist(),
       yty=float(y@y),rmse=float(np.sqrt(err@err/n)),condition=float(sing.max()/sing.min()),
       feature_order=['b','m','b*m'])
    verify_fit(model)
    return model

def verify_fit(m):
    n=m['n']
    require(n>0 and m['penalty']==PENALTY and m['feature_order']==['b','m','b*m'],'fit metadata')
    lhs=np.array(m['xtx']); rhs=np.array(m['xty'])
    require(lhs.shape==(4,4) and rhs.shape==(4,),'moment shape')
    np.testing.assert_allclose(np.array(m['x_sum'])/n,m['mean'],rtol=1e-10,atol=1e-12)
    np.testing.assert_allclose(np.sqrt(np.array(m['centered_ss'])/n),m['scale'],rtol=1e-10,atol=1e-12)
    active=np.array(m['scale'])>=1e-12
    require(active.tolist()==m['active'],'active columns')
    np.testing.assert_allclose(np.diag(lhs)/n,np.r_[1,active],rtol=1e-9,atol=1e-10)
    np.testing.assert_allclose(rhs[0]/n,m['y_mean'],rtol=1e-10,atol=1e-10)
    coef=np.linalg.solve(lhs/n+np.diag([0]+[PENALTY]*3),rhs/n)
    np.testing.assert_allclose(coef,[m['alpha'],*m['beta']],rtol=1e-10,atol=2e-10)
    mse=(m['yty']-2*coef@rhs+coef@lhs@coef)/n
    np.testing.assert_allclose(mse,m['rmse']**2,rtol=1e-9,atol=1e-8)

def score(b,p,m):
    active=np.asarray(m['active'],bool)
    z=(features(b,p)-m['mean'])/np.where(active,m['scale'],1)*active
    # Fixed evaluation order makes batching immaterial, including at the zero veto.
    out=m['alpha']+np.sum(z*m['beta'],axis=1)
    require(np.isfinite(out).all(),'invalid value score')
    return out

def screen(c,arm,rule,v,cutoff=None):
    s=side(c['ps'][arm]); b=c['B']
    ok=(c['t']+600200<c['end'])&(b>=(.20 if rule=='p20' else c['native']))
    if rule=='value':ok &= (v>0)
    elif rule=='matched':ok &= (False if cutoff is None else b>=cutoff)
    elif rule not in ('native','p20'):raise ValueError(rule)
    return np.where(ok,s,0).astype('i1')

def choose(counts,target):
    q=np.asarray(counts)
    require(q.shape==(201,) and q.dtype.kind in 'iu' and np.all(q>=0) and target>=0,'count vector')
    if target==0:return None,0,[]
    err=np.abs(q.astype('i8')-target)
    ties=np.flatnonzero(err==err.min()).tolist()
    j=ties[0]
    return j/200,int(q[j]),ties

def validate_match(m):
    c,k,ties=choose(m['counts'],m['target'])
    require((c,k,ties)==(m['cutoff'],m['attained'],m['ties']) and m['off_count']==0, 'match verification')

def match(c,h,v,scan):
    require(len(c['t'])>0,'empty matching quarter')
    val=screen(c,'N','value',v)
    target=len(scan(c,h,val)[1])
    counts=[len(scan(c,h,screen(c,'N','matched',v,j/200))[1]) for j in range(201)]
    cutoff,attained,ties=choose(counts,target)
    return dict(cutoff=cutoff,counts=counts,off_count=0,target=target,attained=attained,ties=ties)
