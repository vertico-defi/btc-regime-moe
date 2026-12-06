"""Validate API/CSV mapping on prespecified one-minute November overlaps."""
import collections,csv,datetime,gzip,json
from decimal import Decimal
from pathlib import Path
import requests
MINUTES=['2026-11-20T12:00:00+00:00','2026-11-25T18:00:00+00:00','2026-11-30T23:59:00+00:00']
def main():
 starts=[int(datetime.datetime.fromisoformat(x).timestamp()) for x in MINUTES];api={};counts=[]
 for s in starts:
  r=requests.get('https://api.gateio.ws/api/v4/spot/trades',params={'currency_pair':'BTC_USDT','from':s,'to':s+60,'limit':1000,'page':1},timeout=(10,25));r.raise_for_status();rows=r.json()
  if not isinstance(rows,list) or len(rows)>=1000:raise ValueError('overlap API page is incomplete')
  counts.append(len(rows))
  for x in rows:
   t=Decimal(x['create_time_ms'])/1000
   if s<=t<s+60:api[int(x['sequence_id'])]=(Decimal(str(x['price'])),Decimal(str(x['amount'])),x['side'],t)
 arc={};src=Path('runs/fallback_confirmation/raw/spot/deals/202611/BTC_USDT-202611.csv.gz')
 with gzip.open(src,'rt') as f:
  for x in csv.reader(f):
   t=Decimal(x[0])
   if any(s<=t<s+60 for s in starts):arc[int(x[1])]=(Decimal(x[2]),Decimal(x[3]),'buy' if x[4]=='2' else 'sell',t)
 common=api.keys()&arc.keys();m=collections.Counter(tuple(i for i in range(4) if api[k][i]!=arc[k][i]) for k in common);assert set(api)==set(arc) and len(api)==879 and m=={(2,):879};result={'minutes_utc':MINUTES,'api_page_counts':counts,'api_and_csv_same_id_count':len(common),'matching_price_quantity_timestamp':len(common),'opposite_side_count':m[(2,)],'note':'sampled mapping only, not a proof of December convention; no raw records published'};Path('runs/fallback_confirmation/gate-side-overlap.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)
if __name__=='__main__':main()
