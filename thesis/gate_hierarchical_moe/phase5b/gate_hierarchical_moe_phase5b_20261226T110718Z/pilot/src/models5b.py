"""Frozen Phase 5B economic signals, constrained heads and mixtures."""
import numpy as np
POLICIES=('E1','E2','E3','E4','E5','E6','F4','Z6','F6','K4','K6','ACT6','OP','OL')
def signals(X,U,L):
 X,U,L=(np.asarray(a,dtype=np.float64) for a in (X,U,L));n=len(X)
 if X.shape!=(n,9) or U.shape!=(n,8) or L.shape!=(n,8) or not all(np.isfinite(a).all() for a in (X,U,L)):raise ValueError('invalid feature arrays')
 T,Z,J,R=X[:,:4].T;u2,u10,u30,_,growth,_,efficiency,_=U.T;imb,_,_,_,_,di,dv,ds=L.T
 trend=np.where((T*u10>0)&(u10*u30>0),u10*efficiency,0.)
 two=np.sqrt(2.)*u2;prior8=np.sqrt(10.)*u10-two;along=np.sign(prior8)*two
 exhaustion=np.where((np.abs(prior8)>=np.sqrt(8.))&(along>=0.)&(along<np.abs(prior8)/4.),-(prior8-4.*two)/np.sqrt(8.),0.)
 burst=np.where((growth>0)&(J*u2>0)&(np.abs(J)>=1.),J*np.tanh(growth),0.)
 prev=imb-di;recovery=np.where((prev*di<0)&(dv>0)&(ds<=0),np.sign(di)*np.minimum(np.abs(prev),np.abs(di)),0.)
 return np.column_stack((trend,R,exhaustion,burst,imb,recovery))
def fit_head(s,y):
 s=np.asarray(s,dtype=np.float64);y=np.asarray(y,dtype=np.float64)
 if s.ndim!=1 or s.shape!=y.shape or not len(s) or not np.isfinite(s).all() or not np.isin(y,[0.,1.]).all():raise ValueError('invalid head sample')
 active=s!=0.;count=int(active.sum())
 if not count:return {'scale':1.,'gain':0.,'active':0,'status':'unsupported','trace':[]}
 x=s[active];target=y[active];scale=max(float(np.sqrt(np.mean(x*x))),1e-8);x=np.clip(x/scale,-3.,3.)
 def grad(a):return float(np.mean(x*(1./(1.+np.exp(-a*x))-target))+.001*a)
 lo=0.;hi=2.;gl=grad(lo);gh=grad(hi);trace=[]
 if gl>=0.:gain=lo;status='lower_bound'
 elif gh<=0.:gain=hi;status='upper_bound'
 else:
  for _ in range(64):
   mid=(lo+hi)/2.;gm=grad(mid);trace.append([mid,gm])
   if gm>0.:hi=mid
   else:lo=mid
  gain=(lo+hi)/2.;status='interior'
 z=gain*x;loss=float(np.mean(np.logaddexp(0.,z)-target*z)+.0005*gain*gain);final=grad(gain)
 if not np.isfinite([scale,gain,loss,final]).all() or not 0<=gain<=2 or (status=='interior' and abs(final)>1e-10):raise ArithmeticError('head optimum invalid')
 return {'scale':scale,'gain':gain,'active':count,'positive':int(target.sum()),'one_class':bool(np.unique(target).size==1),'status':status,'loss':loss,'gradient':final,'boundary_gradients':[gl,gh],'trace':trace}
def forecasts(S,scales,gains):
 S=np.asarray(S,dtype=np.float64);scales=np.asarray(scales,dtype=np.float64);gains=np.asarray(gains,dtype=np.float64)
 if S.ndim!=2 or S.shape[1]!=6 or scales.shape!=(6,) or gains.shape!=(6,) or not all(np.isfinite(a).all() for a in (S,scales,gains)) or np.any(scales<=0) or np.any((gains<0)|(gains>2)):raise ValueError('invalid forecast input')
 x=np.clip(S/scales,-3.,3.);return 1./(1.+np.exp(-x*gains))
def project(v):
 v=np.asarray(v,dtype=np.float64)
 if v.ndim!=1 or not v.size or not np.isfinite(v).all():raise ValueError('simplex input')
 u=np.sort(v)[::-1];shift=(np.cumsum(u)-1.)/np.arange(1,len(u)+1);j=np.flatnonzero(u>shift)[-1];return np.maximum(v-shift[j],0.)
def fit_constant(F,y):
 F=np.asarray(F,dtype=np.float64);y=np.asarray(y,dtype=np.float64)
 if F.ndim!=2 or not len(F) or F.shape[1] not in (4,6) or y.shape!=(len(F),) or not np.isin(y,[0.,1.]).all() or not np.isfinite(F).all() or not ((F>0.)&(F<1.)).all():raise ValueError('invalid allocator sample')
 Q=np.where(y[:,None]==1.,F,1.-F);w0=np.full(F.shape[1],1./F.shape[1]);w=w0.copy();Qc=Q-Q.mean(axis=1,keepdims=True);step=1.;trace=[]
 def objective(z):return float(-np.log(Q@z).mean()+.0005*np.sum((z-w0)**2))
 initial=objective(w0)
 for iteration in range(50000):
  prob=Q@w;grad=-np.mean(Qc/prob[:,None],axis=0)+.001*(w-w0);residual=float(np.max(np.abs(w-project(w-grad))));trace.append([iteration,objective(w),residual])
  if residual<=1e-9:
   obj=objective(w)
   if abs(w.sum()-1)>1e-12 or np.any(w<0) or obj>initial+1e-12:raise ArithmeticError('allocator optimality invalid')
   return {'weights':w,'objective':obj,'uniform_objective':initial,'projected_residual':residual,'iterations':iteration,'trace':trace}
  step=min(1024.,2.*step)
  for _ in range(60):
   nxt=project(w-step*grad);dx=nxt-w;norm=float(dx@dx);curvature=float(np.mean((Qc@dx)**2/(prob*(Q@nxt)))+.001*norm)
   if norm>0. and step*curvature<=.95*norm:w=nxt;break
   step*=.5
  else:raise ArithmeticError('allocator line search')
 raise ArithmeticError('allocator iteration limit')
def policies(S,F,w4,w6):
 S=np.asarray(S,dtype=np.float64);F=np.asarray(F,dtype=np.float64);w4=np.asarray(w4,dtype=np.float64);w6=np.asarray(w6,dtype=np.float64)
 if S.ndim!=2 or S.shape[1]!=6 or F.shape!=S.shape or w4.shape!=(4,) or w6.shape!=(6,) or not all(np.isfinite(z).all() for z in (S,F,w4,w6)) or np.any((F<0)|(F>1)) or np.any(w4<0) or np.any(w6<0) or abs(w4.sum()-1)>1e-12 or abs(w6.sum()-1)>1e-12:raise ValueError('invalid policy inputs')
 active=S!=0.;count=active.sum(1);avg=np.full(len(F),.5);np.divide(np.sum(np.where(active,F,0.),axis=1),count,out=avg,where=count>0)
 k4=np.sum(F[:,:4]*w4,axis=1);k6=np.sum(F*w6,axis=1);k4[np.all(F[:,:4]==.5,axis=1)]=.5;k6[np.all(F==.5,axis=1)]=.5
 return np.column_stack((F,F[:,:4].mean(1),(F[:,:4].sum(1)+1.)/6.,F.mean(1),k4,k6,avg))
