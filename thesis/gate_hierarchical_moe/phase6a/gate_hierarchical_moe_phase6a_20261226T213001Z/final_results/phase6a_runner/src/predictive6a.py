"""Pure score summaries for matched observed-hit and active-only cohorts."""
import numpy as np

def summarize(probabilities,mask,outcome):
 p=np.asarray(probabilities,dtype=np.float64);m=np.asarray(mask,dtype=bool);y=np.asarray(outcome,dtype=np.float64)
 if p.ndim==1:p=p[:,None]
 if p.ndim!=2 or m.shape!=(len(p),) or y.shape!=(len(p),) or not np.isfinite(p).all() or np.any((p<0)|(p>1)) or not np.isin(y[m],[0.,1.]).all():raise ValueError('invalid score cohort')
 labels=y[m];q=p[m];rows=[]
 for j in range(p.shape[1]):
  raw=q[:,j];clipped=np.clip(raw,1e-12,1-1e-12);ll=-(labels*np.log(clipped)+(1-labels)*np.log1p(-clipped));br=(raw-labels)**2;bins=[]
  for i in range(10):
   z=(raw>=i/10)&((raw<(i+1)/10) if i<9 else (raw<=1));bins.append({'count':int(z.sum()),'probability_sum':float(raw[z].sum()),'upper_count':int(labels[z].sum())})
  rows.append({'count':len(raw),'upper_count':int(labels.sum()),'lower_count':int(len(labels)-labels.sum()),'log_loss_sum':float(ll.sum()),'brier_sum':float(br.sum()),'exact_ties':int(np.count_nonzero(raw==.5)),'near_ties_1e-12':int(np.count_nonzero(abs(raw-.5)<=1e-12)),'mean_absolute_confidence':float(np.mean(abs(raw-.5))) if len(raw) else None,'reliability':bins})
 return rows

def classification(probability,mask,outcome):
 p=np.asarray(probability,dtype=np.float64);m=np.asarray(mask,dtype=bool);y=np.asarray(outcome,dtype=np.float64)
 if p.ndim!=1 or m.shape!=p.shape or y.shape!=p.shape or not np.isin(y[m],[0.,1.]).all():raise ValueError('invalid classification cohort')
 p=p[m];y=y[m];calls=np.where(p>=.55,1,np.where(p<=.45,-1,0));lp=int(np.count_nonzero((calls==1)&(y==1)));lf=int(np.count_nonzero((calls==1)&(y==0)));sp=int(np.count_nonzero((calls==-1)&(y==0)));sf=int(np.count_nonzero((calls==-1)&(y==1)));called=int(np.count_nonzero(calls));safe=lambda a,b:float(a/b) if b else None
 return {'denominator':len(p),'called':called,'coverage':safe(called,len(p)),'long_correct':lp,'long_incorrect':lf,'short_correct':sp,'short_incorrect':sf,'abstentions':len(p)-called,'long_precision':safe(lp,lp+lf),'long_recall_among_calls':safe(lp,lp+sf),'short_precision':safe(sp,sp+sf),'short_recall_among_calls':safe(sp,sp+lf),'long_f1_among_calls':safe(2*lp,2*lp+lf+sf),'short_f1_among_calls':safe(2*sp,2*sp+lf+sf)}
