import sys
sys.path.insert(0,'src')
import pandas as pd
from volatility_selector import boot

def test_paired_block_interval():
 days=pd.date_range('2025-01-01',periods=21,freq='D').strftime('%Y-%m-%d');rows=[]
 for d in days:
  rows.extend([{'date':d,'group':'a','resolved':10,'hits':6},{'date':d,'group':'b','resolved':10,'hits':4}])
 ci=boot(pd.DataFrame(rows),'a','b','hits',draws=100);assert all(abs(x-.2)<1e-12 for x in ci)
if __name__=='__main__':test_paired_block_interval();print('paired day-block resampling passed')
