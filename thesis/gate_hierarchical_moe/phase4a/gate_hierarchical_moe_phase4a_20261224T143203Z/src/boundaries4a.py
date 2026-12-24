"""Independent checks of monthly L1 feature continuity on authenticated outputs."""
import json,math,os
from pathlib import Path
import numpy as np
from inputs4a import ROOT
from feature_stage4a import MONTHS,sha,atomic

def _base(book):
 pb,qb,pa,qa=map(float,book);m=(pb+pa)/2
 return (qb-qa)/(qb+qa),math.log(m*(qb+qa)),10000*(pa-pb)/m

def run():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('boundary checks require resource guard')
 checked=0;unavailable=0;eligible=0;results=[]
 for before,month in zip(MONTHS,MONTHS[1:]):
  old=ROOT/'l1_projection'/f'{before}.json';new=ROOT/'l1_projection'/f'{month}.json';feature=ROOT/'features'/f'{month}.npz';receipt=ROOT/'features'/f'{month}.json'
  if sha(feature)!=json.loads(receipt.read_text())['sha256']:raise ValueError('feature receipt changed '+month)
  prev=json.loads(old.read_bytes())[-1];curr=json.loads(new.read_bytes())[0]
  if curr['utc_ms']-prev['utc_ms']!=60000:raise ValueError('monthly clock discontinuity '+month)
  a,b=prev['row'],curr['row'];valid=lambda row:bool(row and row['valid'] and not row['duplicate'])
  with np.load(feature,allow_pickle=False) as z:
   t=z['selected_timestamp'];where=np.searchsorted(t,curr['utc_ms']);present=where<len(t) and t[where]==curr['utc_ms']
   if present:
    eligible+=1
    if not valid(a) or not valid(b):raise ValueError('invalid common month boundary')
    p=_base(a['book']);c=_base(b['book']);expected=np.array([c[i]-p[i] for i in range(3)])
    actual=z['L'][where,5:8]
    if not np.allclose(actual,expected,rtol=0,atol=2e-12):raise ValueError('L1 feature discontinuity '+month)
    checked+=1
   else:unavailable+=1
  results.append({'month':month,'previous':before,'previous_l1_valid':valid(a),'current_l1_valid':valid(b),'common_first_minute':bool(present)})
 if checked+unavailable!=48:raise AssertionError('missing boundary')
 result={'status':'pass','boundaries':48,'common_first_minute_checked':checked,'not_common_first_minute':unavailable,'max_absolute_tolerance':2e-12,'results':results}
 atomic('feature_boundaries.json',result);print(json.dumps(result),flush=True);return result
