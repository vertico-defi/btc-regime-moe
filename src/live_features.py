"""Online equivalent of study.features for contiguous, valid 30-second bars."""
from collections import deque
import numpy as np

class OnlineFeatures:
 def __init__(self,lookback=336):
  self.lookback=lookback;self.previous=None;self.greturns=deque(maxlen=lookback);self.oreturns=deque(maxlen=lookback)
 def reset(self):self.previous=None;self.greturns.clear();self.oreturns.clear()
 def add(self,r):
  # Caller must reset for any invalid or missing grid bar.
  if self.previous is None:self.previous=r;return None
  gret=r['mid']-self.previous['mid'];oret=r['omid']-self.previous['omid'];self.previous=r;self.greturns.append(gret);self.oreturns.append(oret)
  if len(self.greturns)<self.lookback:return None
  g=np.asarray(self.greturns);o=np.asarray(self.oreturns)
  return np.asarray([r['gspread'],r['gimb'],r['gcount'],r['gvolume'],r['gage'],gret,g.mean(),g.std(ddof=1),r['omid']-r['mid'],r['ospread'],r['oimb'],r['ocount'],r['ovolume'],r['oage'],oret,o.mean()],dtype=np.float32)
