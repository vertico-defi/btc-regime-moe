import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import numpy as np
import evaluation5b as e,offline_verify5b as o

class Independent(unittest.TestCase):
 def test_annual_axes_linking_and_all_bootstraps(self):
  rng=np.random.default_rng(47);d=rng.normal(.0001,.001,size=(1096,3,14));ext=np.empty((3,3,14,5));selected=np.array([0,2,5]);annual=[]
  for y,band in enumerate(e.PARTS):
   w=np.cumprod(1+d[band],axis=0);peak=np.maximum.accumulate(np.concatenate((np.ones((1,3,14)),w),axis=0),axis=0)[1:];ext[y,:,:,0]=np.minimum(1,w.min(0));ext[y,:,:,1]=np.maximum(1,w.max(0));ext[y,:,:,2]=w[-1];ext[y,:,:,3]=(1-w/peak).max(0);ext[y,:,:,4]=2.
   ret=e.annual_returns(d[band]);sharp=e.sharpe(d[band]);
   for j,name in enumerate(e.POLICIES+('S',)):
    k=int(selected[y]) if name=='S' else j;rows=[{'seed':42+i,'gross_return':float(ret[i,k]),'sharpe':float(sharp[i,k]),'max_drawdown':float(ext[y,i,k,3]),'turnover':float(ext[y,i,k,4])} for i in range(3)]
    annual.append({'year':2023+y,'policy':name,'seeds':rows,'mean_gross_return':float(ret[:,k].mean()),'mean_sharpe':float(sharp[:,k].mean()),'defined_sharpes':3,'mean_max_drawdown':float(ext[y,:,k,3].mean()),'mean_turnover':float(ext[y,:,k,4].mean())})
  sd,se=e.alias(d,ext,selected);panel=np.concatenate((d,sd[:,:,None]),2);ep=np.concatenate((ext,se[:,:,None,:]),2);v=e.linked(panel,ep);linked=[]
  for j,name in enumerate(e.POLICIES+('S',)):
   linked.append({'policy':name,'seeds':[{'seed':42+i,**{k:float(x[i,j]) for k,x in v.items()}} for i in range(3)],'mean':{k:float(x[:,j].mean()) for k,x in v.items()},'defined_sharpes':3})
  self.assertTrue(np.array_equal(o._metrics(d,ext,selected,annual,linked),panel))
  sums=rng.normal(0,.01,(1096,3));counts=np.ones((1096,3),dtype=np.int64);intervals=e.inference(d,ext,selected,sums,counts);o._intervals(panel,sums,counts,intervals)
  annual[0]['seeds'][0]['gross_return']+=.01
  with self.assertRaisesRegex(ValueError,'annual'):o._metrics(d,ext,selected,annual,linked)
if __name__=='__main__':unittest.main()
