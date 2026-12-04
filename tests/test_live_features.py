import sys
sys.path.insert(0,'src')
import numpy as np,pandas as pd
from study import features,STEP
from live_features import OnlineFeatures

def test_replay():
 d=pd.read_parquet('runs/study/prepared/2024-10.parquet').iloc[:5000].copy().reset_index(drop=True);x,valid=features(d,336);f=OnlineFeatures();matched=0
 for i,r in d.iterrows():
  if not valid[i] or (i and d.t.iloc[i]-d.t.iloc[i-1]!=STEP):f.reset();continue
  q=f.add(r)
  if np.isfinite(x[i]).all():assert q is not None and np.allclose(q,x[i],rtol=1e-6,atol=1e-5);matched+=1
 assert matched>100
 print('historical replay matched',matched,'feature vectors')
if __name__=='__main__':test_replay()
