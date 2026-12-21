import csv,json
from collections import Counter
from pathlib import Path
P=Path(__file__).resolve().parent;source=P/'data/phase0_precision.csv';target=P/'data/phase0_precision_ambiguous.csv';n=eligible=0;byyear=Counter()
with source.open() as f,target.open('w',newline='') as g:
 r=csv.DictReader(f);w=csv.DictWriter(g,fieldnames=r.fieldnames);w.writeheader()
 for row in r:
  if row['censor_reason']!='precision_ambiguous':continue
  n+=1;eligible+=int(row['eligible_at_t']);byyear[row['decision_utc_ms'][:3]]+=1;w.writerow(row)
print(json.dumps({'ambiguous':n,'eligible_old_31min_mask':eligible,'ambiguous_rows':str(target)}),flush=True)
