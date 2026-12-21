"""Verify precision scan agrees except exact-decimal-resolved rows."""
import csv,json
from pathlib import Path
P=Path(__file__).resolve().parent
fix={str(x['decision_utc_ms']):x for x in json.loads((P/'data/phase0_precision_resolved.json').read_text())};count=0
with (P/'data/phase0_corrected.csv').open() as a,(P/'data/phase0_precision.csv').open() as b:
 x,y=csv.DictReader(a),csv.DictReader(b)
 for r,s in zip(x,y):
  assert r['decision_utc_ms']==s['decision_utc_ms'];
  if s['censor_reason']=='precision_ambiguous':
   z=fix[r['decision_utc_ms']];s['outcome']=str(z['resolved_outcome']);s['hit_utc_ms']=str(z['resolved_hit_utc_ms']);s['label_observed']='1';s['censor_reason']=''
  for k in ('anchor_observed','label_observed','outcome','hit_utc_ms','censor_reason'):
   assert r[k]==s[k],(r['decision_utc_ms'],k,r[k],s[k])
  count+=1
assert count==2368800
print('FULL_PRECISION_RECONCILIATION_PASS',count,'exact_raw_resolutions',len(fix))
