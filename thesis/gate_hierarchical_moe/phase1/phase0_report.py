"""Training-side only coverage summaries; never summarize evaluation-only labels."""
import json,csv,datetime
from collections import Counter,defaultdict
from pathlib import Path
P=Path(__file__).resolve().parent;spec=json.loads((P/'split_manifest.json').read_text());counts=defaultdict(Counter)
def ts(s):return int(datetime.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()*1000)
with (P/'data/phase0_corrected.csv').open() as f:
 for row in csv.DictReader(f):
  t=int(row['decision_utc_ms']);month=datetime.datetime.fromtimestamp(t/1000,datetime.timezone.utc).strftime('%Y-%m')
  for fold in spec['folds']:
   for block in ('A','B','C'):
    a,b=map(ts,fold[block]);
    if not a<=t<b:continue
    z=counts[(fold['fold'],block,month)];z['total']+=1
    if int(row['eligible_at_t']):
     z['eligible']+=1
     if t+600200<b:
      z['purged_eligible']+=1;out=int(row['outcome']);z[{-1:'censored',0:'neither',1:'up',2:'down'}[out]]+=1;z['anchor_missing']+=1-int(row['anchor_observed'])
     else:z['boundary_purged']+=1
fields=['fold','block','month','total','eligible','purged_eligible','boundary_purged','anchor_missing','censored','neither','up','down'];(P/'results').mkdir(exist_ok=True)
with (P/'results/phase0_training_monthly.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
 for (fold,block,month),c in sorted(counts.items()):w.writerow(dict(fold=fold,block=block,month=month,**{k:c[k] for k in fields[3:]}))
print('REPORT_WRITTEN',len(counts))
