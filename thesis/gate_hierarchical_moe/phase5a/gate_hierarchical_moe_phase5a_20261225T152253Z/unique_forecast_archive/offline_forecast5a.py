"""Offline inventory and routing-denominator checks for unique-bank summaries."""
import hashlib,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def main():
 path=ROOT/'forecast_addendum/unique_forecasts.json';v=json.loads((ROOT/'forecast_addendum/VERIFIED.json').read_text());x=json.loads(path.read_text());prov=json.loads((ROOT/'review/PROVENANCE.json').read_text());rp=ROOT/'review/tables/routing_room.json'
 if v.get('status')!='pass_unique_forecast_addendum' or v.get('output_sha256')!=hashlib.sha256(path.read_bytes()).hexdigest() or x['design_sha256']!=prov['design_sha256'] or x['annual_lock_sha256']!=prov['annual_lock_sha256'] or x['source_routing_sha256']!=hashlib.sha256(rp.read_bytes()).hexdigest():raise ValueError('unique-bank provenance mismatch')
 routes=json.loads(rp.read_text());groups=x['unique_package_routing'];rows=x['forecast_distributions']
 if len(groups)!=9 or len(rows)!=108:raise ValueError('unique-bank inventory')
 fields=('eligible','p20','reachable','both_sides','threshold_only');keys=set()
 for r in groups:
  key=(r['fold'],r['upstream_seed'])
  if key in keys or key[0] not in (1,2,3) or key[1] not in (42,43,44):raise ValueError('invalid package key')
  keys.add(key);matches=[a for a in routes if (a['fold'],a['upstream_seed'])==key]
  if len(matches)!=6 or any(any(a[k]!=r[k] for k in fields) for a in matches) or sum(a['actual_changed'] for a in matches)!=r['actual_changed_calls_across_comparisons']:raise ValueError('routing denominator mismatch')
 if any(sum(r[k] for r in groups)!=x['unique_package_totals'][k] for k in fields):raise ValueError('routing total mismatch')
 keys=set()
 for r in rows:
  key=(r['fold'],r['upstream_seed'],r['expert'],r['screen'])
  if key in keys or key[0] not in (1,2,3) or key[1] not in (42,43,44) or key[2] not in (1,2,3,4) or key[3] not in ('all','own_p20','all_upstream_p20'):raise ValueError('invalid forecast distribution key')
  keys.add(key)
  for field in ('probability','logit'):
   d=r[field]
   if d['count']<0:raise ValueError('negative count')
   if not d['count']:
    if any(d[k] is not None for k in ('mean','sd_population','quantiles')):raise ValueError('nonempty zero-count summary')
   else:
    q=d['quantiles'];vals=[q[k] for k in ('min','p05','p25','median','p75','p95','max')]
    if not all(math.isfinite(a) for a in [d['mean'],d['sd_population'],*vals]) or d['sd_population']<0 or vals!=sorted(vals) or (field=='probability' and not 0<=vals[0]<=vals[-1]<=1):raise ValueError('invalid distribution')
  if r['probability']['count']!=r['logit']['count']:raise ValueError('forecast distribution count mismatch')
 print(json.dumps({'status':'pass_offline_unique_forecast_addendum','forecast_rows':len(rows),'unique_packages':len(groups),'limitation':'Forecast distributions cannot be recomputed without private historical inputs.'},sort_keys=True))
if __name__=='__main__':main()
