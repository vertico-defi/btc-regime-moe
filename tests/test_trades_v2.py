import gzip
from pathlib import Path
import sys
import tempfile
import pandas as pd
sys.path.insert(0,'src')
from trades_v2 import run

def test_boundary_and_ambiguous_ties():
 with tempfile.TemporaryDirectory() as d:
  root=Path(d); base=root/'data'; out=root/'out.parquet'
  for month, rows in {'202409':['1727740799.000000,1,100,1,1'], '202410':['1727740801.000000,2,101,1,1','1727740801.000000,3,102,1,1','1727740800.000000,4,99,1,1'], '202411':['1730419201.000000,5,105,1,1']}.items():
   p=base/month/f'BTC_USDT-{month}.csv.gz';p.parent.mkdir(parents=True,exist_ok=True)
   with gzip.open(p,'wt') as f:f.write('\n'.join(rows)+'\n')
  stats=run('202410',base,out); df=pd.read_parquet(out);first=df.iloc[0];last=df.iloc[-1]
  assert first.previous_id==1 and first.next_ambiguous and first.next_us==1727740801000000
  assert last.next_id==5 and last.next_us==1730419201000000
  assert stats['next_unresolved']==0
if __name__=='__main__':test_boundary_and_ambiguous_ties();print('trade tie, strict timestamp, inversion, and month-boundary test passed')
