"""Phase 5B signal formulas, adapted without parameter fitting."""
import numpy as np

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

def scales(signal,hit_mask):
 s=np.asarray(signal,dtype=np.float64);m=np.asarray(hit_mask,dtype=bool)
 if s.ndim!=2 or s.shape[1]!=6 or m.shape!=(len(s),) or not np.isfinite(s).all():raise ValueError('invalid signal scale inputs')
 scale=np.ones(6,dtype=np.float64);count=np.zeros(6,dtype=np.int64)
 for j in range(6):
  x=s[m&(s[:,j]!=0),j];count[j]=len(x)
  if len(x):scale[j]=max(float(np.sqrt(np.mean(x*x))),1e-8)
 return scale,count
