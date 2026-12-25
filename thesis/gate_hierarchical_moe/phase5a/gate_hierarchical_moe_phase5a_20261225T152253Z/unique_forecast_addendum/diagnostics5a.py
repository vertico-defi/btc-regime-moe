"""Unique-bank forecast distributions and routing denominators, post-lock."""
import json,sys
from collections import defaultdict
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'phase5a_runner/src'))
import numpy as np
import annual_lock5a,core5a,hmmfit5a
from worker5a import Context

def distribution(values):
 a=np.asarray(values,dtype=np.float64)
 if a.ndim!=1 or not np.isfinite(a).all():raise ValueError('invalid forecast distribution')
 if not len(a):return {'count':0,'mean':None,'sd_population':None,'quantiles':None}
 return {'count':len(a),'mean':float(np.mean(a)),'sd_population':float(np.std(a)),
         'quantiles':{name:float(v) for name,v in zip(('min','p05','p25','median','p75','p95','max'),np.quantile(a,[0,.05,.25,.5,.75,.95,1]))}}

def unique_routing(rows):
 groups=defaultdict(list)
 for row in rows:groups[(row['fold'],row['upstream_seed'])].append(row)
 if len(groups)!=9:raise ValueError('unique routing package inventory')
 result=[];fields=('eligible','p20','reachable','both_sides','threshold_only')
 for (fold,e),items in sorted(groups.items()):
  if len(items)!=6 or {(x['gate_seed'],x['arm']) for x in items}!={(g,a) for g in (42,43,44) for a in ('A','N')}:raise ValueError('routing comparisons missing')
  base={k:items[0][k] for k in fields}
  if any(any(x[k]!=base[k] for k in fields) for x in items):raise ValueError('routing hull denominators differ within upstream package')
  result.append({'fold':fold,'upstream_seed':e,**base,'matched_gate_comparisons':6,
                 'actual_changed_calls_across_comparisons':sum(x['actual_changed'] for x in items)})
 return result

def main():
 ctx=Context();core=core5a.Core(ROOT,ctx.guard);design=core.design();lock=annual_lock5a.verify(ROOT,design,ctx.guard)
 report=json.loads((ROOT/'REPORT_VERIFIED.json').read_text());rp=ROOT/'review/tables/routing_room.json'
 if report['files'].get('tables/routing_room.json')!=hmmfit5a.sha(rp):raise ValueError('routing table changed')
 routing=unique_routing(json.loads(rp.read_text()));rows=[]
 for f in (1,2,3):
  E={e:core.parent.evaluation(core.prior_key(f,e,e,'X1','A')) for e in (42,43,44)};reference=E[42].t
  if any(not np.array_equal(v.t,reference) for v in E.values()):raise ValueError('fold clocks differ')
  end=int(datetime(2023+f,1,1,tzinfo=timezone.utc).timestamp()*1000);lo=int(datetime(2022+f,1,1,tzinfo=timezone.utc).timestamp()*1000)
  core.parent._label_unchanged();labels=core.parent.labels(reference,lo,end,end);core.parent._label_unchanged();ts=labels['timestamp'];pos=np.searchsorted(reference,ts)
  if not np.array_equal(ts,reference[reference+600200<end]) or not np.array_equal(reference[pos],ts):raise ValueError('label clock mismatch')
  ref=json.loads((ROOT/f'scores/fold{f}_e42_g42_X1_A_p20/score.json').read_text())
  if labels.get('prefix_sha256')!=ref.get('label_prefix_sha256') or labels.get('prefix_bytes')!=ref.get('label_prefix_bytes'):raise ValueError('label prefix differs from verified score')
  hit=labels['observed'] & np.isin(labels['outcome'],[1,2]);common=np.ones(len(ts),bool)
  for item in E.values():common &= item.b[pos]>=.20
  for e in (42,43,44):
   core._guard();screens={'all':hit,'own_p20':hit&(E[e].b[pos]>=.20),'all_upstream_p20':hit&common}
   for screen,mask in screens.items():
    for expert in range(4):
     rows.append({'fold':f,'upstream_seed':e,'screen':screen,'expert':expert+1,
                  'probability':distribution(E[e].P[pos,expert][mask]),'logit':distribution(E[e].z[pos,expert][mask])})
   print(json.dumps({'fold':f,'upstream_seed':e,'forecast_rows':len(rows)}),flush=True)
 if len(rows)!=108:raise ValueError('forecast distribution inventory')
 totals={k:sum(r[k] for r in routing) for k in ('eligible','p20','reachable','both_sides','threshold_only')}
 result={'schema':'phase5a-unique-forecast-addendum-v1','design_sha256':design,'annual_lock_sha256':lock['sha256'],
         'source_routing_sha256':hmmfit5a.sha(rp),'forecast_distributions':rows,'unique_package_routing':routing,'unique_package_totals':totals,
         'interpretation':'One row per distinct fold/upstream bank, expert and screen. Forecast summaries use observed evaluation hits; routing uses time-eligible origins. Repeated gate seeds are not counted as independent packages.'}
 out=ROOT/'forecast_addendum/unique_forecasts.json';hmmfit5a._write_once(out,(json.dumps(result,sort_keys=True,allow_nan=False,indent=2)+'\n').encode());rec={'status':'pass_unique_forecast_addendum','design_sha256':design,'annual_lock_sha256':lock['sha256'],'source_routing_sha256':hmmfit5a.sha(rp),'forecast_rows':len(rows),'unique_packages':len(routing),'output_sha256':hmmfit5a.sha(out),'scope':'aggregate historical distributions and unique-package counts; no individual records'}
 hmmfit5a._write_once(ROOT/'forecast_addendum/VERIFIED.json',(json.dumps(rec,sort_keys=True)+'\n').encode());print(json.dumps(rec,sort_keys=True),flush=True)
if __name__=='__main__':main()
