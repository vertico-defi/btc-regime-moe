"""Independent numerical spot checks of constructed price and L1 feature rows."""
import json,math,os
from pathlib import Path
import numpy as np
from inputs4a import ROOT
from feature_stage4a import MONTHS,sha,atomic

def reference(window,previous,current):
 values=np.log(np.asarray(window,dtype=np.float64));r=values[1:]-values[:-1];mu=float(sum(r)/30);vol=max(float(np.sqrt(np.mean((r-mu)**2))),1e-8)
 weight=[(9/11)**j for j in range(30)];disp=sum(weight[j]*(values[-1]-values[-1-j]) for j in range(30))/sum(weight)
 den2=sum(r*r);den1=sum(abs(r));r5=math.sqrt(float(np.mean(r[-5:]**2)));r30=math.sqrt(float(np.mean(r*r)))
 u=np.array([(values[-1]-values[-1-k])/(math.sqrt(k)*vol) for k in (2,10,30)]+[disp/vol,math.log(max(r5,1e-8)/max(r30,1e-8)),sum(r*abs(r))/den2 if den2 else 0.,abs(sum(r))/den1 if den1 else 0.,(values[-1]-max(values))/vol])
 def one(book):
  pb,qb,pa,qa=map(float,book);m=(pb+pa)/2;imb=(qb-qa)/(qb+qa);dep=math.log(m*(qb+qa));spread=10000*(pa-pb)/m
  return imb,dep,spread
 i,v,s=one(current);ip,vp,sp=one(previous)
 return u,np.array([i,abs(i),v,s,.5*s*i,i-ip,v-vp,s-sp])

def run():
 if not os.environ.get('PHASE4A_GUARD_PID'):raise RuntimeError('input checks require guard')
 records=[];mxu=0.;mxl=0.
 for index,month in enumerate(MONTHS):
  p=ROOT/'features'/f'{month}.npz';r=json.loads((ROOT/'features'/f'{month}.json').read_text())
  if sha(p)!=r['sha256']:raise ValueError('feature output mismatch '+month)
  rows=json.loads((ROOT/'l1_projection'/f'{month}.json').read_bytes());prev=json.loads((ROOT/'l1_projection'/f'{MONTHS[index-1]}.json').read_bytes())[-30:] if index else []
  both=prev+rows;start=len(prev);start_time=both[0]['utc_ms']
  with np.load(p,allow_pickle=False) as z:
   t=z['selected_timestamp'];u=z['U'];l=z['L']
   if len(t)==0:
    records.append({'month':month,'checked':0});continue
   picks=np.unique(np.linspace(0,len(t)-1,min(32,len(t)),dtype=int))
   for pos in picks:
    ix=(int(t[pos])-start_time)//60000
    if ix<30 or ix>=len(both) or both[ix]['utc_ms']!=t[pos]:raise ValueError('sample feature clock mismatch')
    sequence=both[ix-30:ix+1]
    if any(not q['row'] or not q['row']['valid'] or q['row']['duplicate'] for q in sequence):raise ValueError('sample includes invalid feature window')
    mid=[(float(q['row']['book'][0])+float(q['row']['book'][2]))/2 for q in sequence]
    a,b=reference(mid,both[ix-1]['row']['book'],both[ix]['row']['book'])
    eu=float(np.max(np.abs(a-u[pos])));el=float(np.max(np.abs(b-l[pos])));mxu=max(mxu,eu);mxl=max(mxl,el)
    if not np.allclose(a,u[pos],rtol=0,atol=1e-9) or not np.allclose(b,l[pos],rtol=0,atol=2e-10):raise ValueError(f'independent feature mismatch {month}: {eu}, {el}')
  records.append({'month':month,'checked':len(picks)})
 result={'status':'pass','sampled_rows':sum(v['checked'] for v in records),'price_abs_tolerance':1e-9,'l1_abs_tolerance':2e-10,'price_max_abs_error':mxu,'l1_max_abs_error':mxl,'records':records}
 atomic('feature_numerical_check.json',result);print(json.dumps(result),flush=True);return result
