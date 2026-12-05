"""Independent raw-archive check: first 2025-07-01 UTC bar, excluding right endpoint."""
import csv,gzip,zipfile
from decimal import Decimal
from pathlib import Path
import pandas as pd,numpy as np
start=Decimal('1751328000');end=start+30;gate=[];okx=[]
with gzip.open('../data/gate/spot/BTC-USDT/source/spot/deals/202507/BTC_USDT-202507.csv.gz','rt') as f:
 for row in csv.reader(f):
  t=Decimal(row[0]);
  if start<=t<end:gate.append((row[1],int(row[4]),Decimal(row[3])))
  if t>=end and len(gate)>0:break
with zipfile.ZipFile('../data/okx/spot/BTC-USDT-trades/originals/daily/2025-07-01.zip') as z:
 with z.open(z.namelist()[0]) as f:
  import io
  for row in csv.DictReader(io.TextIOWrapper(f)):
   t=Decimal(row['created_time'])/1000
   if start<=t<end:okx.append((row['trade_id'],row['side'],Decimal(row['size'])))
   if t>=end and len(okx)>0:break
f=pd.read_parquet('runs/trade_direction/2025-07.parquet');row=f[f.t==int((start+30)*1000000)].iloc[0]
for name,rows,buy,expected in [('Gate',gate,2,row.gate_direction),('OKX',okx,'buy',row.okx_direction)]:
 total=sum(q for _,_,q in rows);signed=sum(q if s==buy else -q for _,s,q in rows);v=float(signed/total);assert np.isclose(v,expected,atol=1e-6);print(name,'raw executions',len(rows),'volume BTC',total,'signed ratio',v,'first execution',rows[0])
print('raw archive bars and strict decision boundary verified')
