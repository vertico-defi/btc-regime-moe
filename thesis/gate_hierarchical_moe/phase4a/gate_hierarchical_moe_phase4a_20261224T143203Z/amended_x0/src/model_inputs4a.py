"""Build Phase 4A model input widths from frozen training-only scalers."""
import numpy as np
from support4a import fit_scaler,transform

def training_scalers(X,U,L,mask):
 return {'base':fit_scaler(X,mask),'price':fit_scaler(U,mask),'l1':fit_scaler(L,mask)}

def inputs(X,h,U,L,scalers):
 X=np.asarray(X,dtype=np.float64);h=np.asarray(h,dtype=np.float64);U=np.asarray(U,dtype=np.float64);L=np.asarray(L,dtype=np.float64)
 n=len(X)
 if X.shape!=(n,9) or h.shape!=(n,5) or U.shape!=(n,8) or L.shape!=(n,8) or not np.isfinite(h).all():raise ValueError('bad Phase 4A input arrays')
 x=transform(X,scalers['base']);u=transform(U,scalers['price']);l=transform(L,scalers['l1'])
 bank1=np.column_stack((x,u));gate1=np.column_stack((h,u));gate2=np.column_stack((gate1,l))
 return {'X0':(x,h),'X1':(bank1,gate1),'X2':(bank1,gate2),'X3':(np.column_stack((bank1,l)),gate2)}
