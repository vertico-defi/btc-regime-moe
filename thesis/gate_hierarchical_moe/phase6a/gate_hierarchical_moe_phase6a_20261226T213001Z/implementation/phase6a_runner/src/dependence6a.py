"""Descriptive year and cross-seed dependence of paired account returns."""
import numpy as np
import analysis6a,diversity6a
PARTS=(slice(0,365),slice(365,731),slice(731,1096))
def compute(daily):
 d=np.asarray(daily,dtype=np.float64)
 if d.shape!=(1096,3,5) or not np.isfinite(d).all() or np.any(d<=-1):raise ValueError('invalid daily dependence panel')
 output={}
 for name,left,right in (('P-G',4,0),('P-GC',4,1)):
  difference=d[:,:,left]-d[:,:,right];years=[];leave=[]
  for yi,sl in enumerate(PARTS):
   x=difference[sl];corr=[]
   for i in range(3):
    for j in range(i+1,3):corr.append({'left_seed':42+i,'right_seed':42+j,**diversity6a.correlate(x[:,i],x[:,j])})
   years.append({'year':2023+yi,'paired_daily_difference_correlations':corr})
   keep=np.ones(1096,dtype=bool);keep[sl]=False;sh=analysis6a.sharpe(d[keep],axis=0);delta=sh[:,left]-sh[:,right];leave.append({'omitted_year':2023+yi,'mean_sharpe_difference':float(np.mean(delta)) if np.isfinite(delta).all() else None,'reason':None if np.isfinite(delta).all() else 'undefined_seed_sharpe'})
  output[name]={'by_year':years,'leave_one_year_out':leave}
 return output
