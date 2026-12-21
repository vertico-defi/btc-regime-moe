"""Explicit keyed, purged training joins; never select E outcomes."""
import numpy as np
from clock import supervised_mask

def training_rows(features,labels,lo,hi,mean,scale):
 ft=np.asarray(features['timestamp']);lt=np.asarray(labels['timestamp'])
 if ft.ndim!=1 or lt.ndim!=1 or ft.dtype!=np.int64 or lt.dtype!=np.int64 or not len(ft) or not len(lt) or not np.all(np.diff(ft)>0) or not np.all(np.diff(lt)>0):raise ValueError('clocks must be unique monotone int64')
 # Select fold/part and strict horizon mask before accessing any outcome.
 rows=np.flatnonzero(supervised_mask(lt,lo,hi));observed=np.asarray(labels['label_observed'])[rows];outcome=np.asarray(labels['outcome'])[rows]
 if not np.isin(observed,[0,1]).all() or not np.isin(outcome[observed.astype(bool)],[0,1,2]).all():raise ValueError('invalid observed labels')
 hits=observed.astype(bool)&np.isin(outcome,[1,2]);rows=rows[hits];chosen=lt[rows];pos=np.searchsorted(ft,chosen)
 if np.any(pos>=len(ft)) or not np.array_equal(ft[pos],chosen):raise ValueError('training label does not join to eligible feature clock')
 c=np.column_stack((features['log_v'][pos],np.abs(features['T'][pos]),np.abs(features['Z'][pos])));mean=np.asarray(mean,dtype=float);scale=np.asarray(scale,dtype=float)
 if mean.shape!=(3,) or scale.shape!=(3,) or not np.isfinite(mean).all() or not np.isfinite(scale).all() or (scale<=0).any():raise ValueError('invalid frozen P transform')
 c=(c-mean)/np.maximum(scale,1e-8);h=np.column_stack((c,features['I'][pos],features['D'][pos]));x=np.column_stack((features['T'][pos],features['Z'][pos],features['J'][pos],features['R'][pos],h));y=(np.asarray(labels['outcome'])[rows]==1).astype(np.float64)
 if x.shape!=(len(y),9) or h.shape!=(len(y),5) or not np.isfinite(x).all():raise ValueError('invalid directional features')
 return {'timestamp':chosen,'X':x,'h':h,'target':y,'feature_index':pos}

def fit_scaler(A_fit_X):
 """Population scaling fitted to caller-supplied A-fit hits only."""
 x=np.asarray(A_fit_X,dtype=np.float64)
 if x.ndim!=2 or x.shape[1]!=9 or not len(x) or not np.isfinite(x).all():raise ValueError('finite nonempty [N,9] A-fit data required')
 mean=x.mean(axis=0);std=x.std(axis=0,ddof=0);constant=std==0;scale=std.copy();scale[constant]=1.
 return {'mean':mean,'scale':scale,'constant':constant}

def apply_scaler(X,scaler):
 x=np.asarray(X,dtype=np.float64);mean=np.asarray(scaler['mean'],dtype=np.float64);scale=np.asarray(scaler['scale'],dtype=np.float64);constant=np.asarray(scaler['constant'],dtype=bool)
 if x.ndim!=2 or x.shape[1]!=9 or mean.shape!=(9,) or scale.shape!=(9,) or constant.shape!=(9,) or not np.isfinite(x).all() or not np.isfinite(mean).all() or not np.isfinite(scale).all() or (scale<=0).any():raise ValueError('invalid scaler or input')
 z=(x-mean)/scale;z[:,constant]=0.;return z
