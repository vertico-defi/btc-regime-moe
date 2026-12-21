"""Scoring on caller-purged observed rows; never used by the execution policy."""
import numpy as np

def _ratio(a,b):return float(a/b) if b else None

def score(b,p,outcome,observed,subset=None,cutoff=None):
 b=np.asarray(b,dtype=np.float64);p=np.asarray(p,dtype=np.float64);y=np.asarray(outcome);obs=np.asarray(observed,dtype=bool)
 if b.ndim!=1 or any(x.shape!=b.shape for x in (p,y,obs)) or not np.isfinite(b).all() or not np.isfinite(p).all() or ((b<0)|(b>1)|(p<0)|(p>1)).any() or not np.isin(y[obs],[0,1,2]).all():raise ValueError('invalid forecasts or observed outcomes')
 q=np.ones(len(b),dtype=bool) if subset is None else np.asarray(subset,dtype=bool)
 if q.shape!=b.shape:raise ValueError('invalid subset')
 use=q&obs;hit=use&((y==1)|(y==2));upper=y==1;lower=y==2;calls=hit&(p!=.5);pred=p>.5
 tp=int((calls&pred&upper).sum());fp=int((calls&pred&lower).sum());fn=int((calls&~pred&upper).sum());tn=int((calls&~pred&lower).sum());precision=_ratio(tp,tp+fp);recall=_ratio(tp,tp+fn);f1=_ratio(2*tp,2*tp+fp+fn)
 n=int(use.sum());nh=int(hit.sum());tgt=upper[hit].astype(float);eps=1e-12;prob=np.where(upper[use],b[use]*p[use],np.where(lower[use],b[use]*(1-p[use]),1-b[use]));joint=np.column_stack((b[use]*p[use],b[use]*(1-p[use]),1-b[use]));target=np.column_stack((upper[use],lower[use],y[use]==0)).astype(float);sel=hit&((p>=.55)|(p<=.45));selup=sel&(p>=.55);seldown=sel&(p<=.45);stp=int((selup&upper).sum());sfp=int((selup&lower).sum());sfn=int((seldown&upper).sum());stn=int((seldown&lower).sum());bhit=(y!=0)
 result={'eligible':int(q.sum()),'observed':n,'censored':int((q&~obs).sum()),'hits':nh,'upper':int((hit&upper).sum()),'lower':int((hit&lower).sum()),'ties':int((hit&(p==.5)).sum()),'non_tie':int(calls.sum()),'non_tie_coverage':_ratio(int(calls.sum()),nh),'accuracy':_ratio(tp+tn,tp+tn+fp+fn),'tp':tp,'fp':fp,'fn':fn,'tn':tn,'precision_upper':precision,'recall_upper':recall,'F1_upper':f1,'selective_calls':int(sel.sum()),'selective_coverage':_ratio(int(sel.sum()),nh),'selective_accuracy':_ratio(stp+stn,int(sel.sum())),'selective_tp':stp,'selective_fp':sfp,'selective_fn':sfn,'selective_tn':stn,'selective_precision_upper':_ratio(stp,stp+sfp),'selective_recall_upper':_ratio(stp,stp+sfn),'selective_F1_upper':_ratio(2*stp,2*stp+sfp+sfn),'direction_log_loss':float(-np.log(np.clip(np.where(upper[hit],p[hit],1-p[hit]),eps,1)).mean()) if nh else None,'direction_brier':float(np.square(p[hit]-tgt).mean()) if nh else None,'joint_log_loss':float(-np.log(np.clip(prob,eps,1)).mean()) if n else None,'joint_brier':float(np.square(joint-target).sum(axis=1).mean()) if n else None,'breakout_log_loss':float(-np.log(np.clip(np.where(bhit[use],b[use],1-b[use]),eps,1)).mean()) if n else None,'breakout_brier':float(np.square(b[use]-bhit[use].astype(float)).mean()) if n else None}
 if cutoff is not None:
  if not 0<cutoff<1:raise ValueError('invalid breakout threshold')
  bp=use&(b>=cutoff);btp=int((bp&bhit).sum());bfp=int((bp&~bhit).sum());bfn=int((use&(b<cutoff)&bhit).sum());btn=int((use&(b<cutoff)&~bhit).sum());result.update(breakout_cutoff=float(cutoff),breakout_positive=int(bp.sum()),breakout_true_positive=btp,breakout_false_positive=bfp,breakout_false_negative=bfn,breakout_true_negative=btn,breakout_precision=_ratio(btp,btp+bfp),breakout_recall=_ratio(btp,btp+bfn),breakout_F1=_ratio(2*btp,2*btp+bfp+bfn),breakout_accuracy=_ratio(btp+btn,n))
 reliability=[]
 for kind,values,maskbase,target in (('direction',p,hit,upper),('breakout',b,use,bhit)):
  bins=np.minimum((values*10).astype(np.int64),9)
  for i in range(10):
   mask=maskbase&(bins==i);c=int(mask.sum());reliability.append({'kind':kind,'bin':i,'count':c,'mean_probability':float(values[mask].mean()) if c else None,'observed_fraction':float(target[mask].mean()) if c else None})
 return result,reliability
