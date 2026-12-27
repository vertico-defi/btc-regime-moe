"""Causal slot-to-minute feature construction. No fitting and no I/O."""
from collections import deque
from decimal import Decimal
import numpy as np
from features4a import price_features,book_features
from signals6a import signals
WARM=18001

def original(prices):
 a=np.asarray(prices,dtype=np.float64)
 if a.shape!=(31,) or not np.isfinite(a).all() or np.any(a<=0):raise ValueError('31 valid minute midpoints required')
 x=np.log(a);r=np.diff(x);raw_vol=float(r.std(ddof=0));v=max(raw_vol,1e-8);mu=x[:-1].mean();s=max(x[:-1].std(ddof=0),1e-8);T=(x[-1]-x[-6])/(np.sqrt(5)*v);Z=(x[-1]-mu)/s;prev=(x[-2]-mu)/s;I=int(abs(prev)>=1 and prev*Z>0 and abs(Z)<abs(prev))
 return {'log_v':float(np.log(v)),'vol':raw_vol,'T':float(T),'Z':float(Z),'J':float(r[-1]/v),'R':float(-Z if I else 0.),'I':I,'D':int(T*Z>0)}

class Clock:
 def __init__(self,mean,std):
  self.mean=np.asarray(mean,dtype=np.float64);self.std=np.asarray(std,dtype=np.float64)
  if self.mean.shape!=(3,) or self.std.shape!=(3,) or not np.isfinite(self.mean).all() or not np.isfinite(self.std).all() or np.any(self.std<=0):raise ValueError('invalid historical context transform')
  self.last=None;self.streak=0;self.minutes=deque(maxlen=31)
 def tick(self,t,quote):
  if type(t) is not int or t%100 or (self.last is not None and t<=self.last):raise ValueError('invalid slot')
  if self.last is not None and t!=self.last+100:self.streak=0;self.minutes.clear()
  self.last=t
  if quote is None:self.streak=0;self.minutes.clear();return None
  if not quote['exchange_ms']<=quote['receive_ms']<=t or t-quote['exchange_ms']>2000:raise ValueError('quote outside causal slot')
  book=tuple(float(quote[k]) for k in ('bid','bid_size','ask','ask_size'))
  # Reuse frozen book validation even before an eligible feature row exists.
  book_features(book,book);mid=float(quote['mid'])
  if not np.isfinite(mid) or mid<=0 or Decimal(str(quote['mid']))!=(Decimal(str(quote['bid']))+Decimal(str(quote['ask'])))/2:raise ValueError('inconsistent midpoint')
  self.streak=min(self.streak+1,WARM)
  if t%60000:return None
  self.minutes.append((t,mid,book))
  if self.streak<WARM or len(self.minutes)!=31:return None
  if any(self.minutes[i][0]+60000!=self.minutes[i+1][0] for i in range(30)):raise ValueError('minute discontinuity')
  f=original([x[1] for x in self.minutes]);ctx=(np.asarray([f['log_v'],abs(f['T']),abs(f['Z'])])-self.mean)/np.maximum(self.std,1e-8);h=np.r_[ctx,f['I'],f['D']];X=np.r_[f['T'],f['Z'],f['J'],f['R'],h];U=price_features(np.log(np.asarray([x[1] for x in self.minutes])));L=book_features(self.minutes[-1][2],self.minutes[-2][2]);S=signals(X[None,:],U[None,:],L[None,:])[0]
  return {'timestamp_ms':t,'original':f,'X0':X,'price_extra':U,'L1':L,'signals':S,'hmm_emission':np.asarray([f['log_v'],U[1]])}
