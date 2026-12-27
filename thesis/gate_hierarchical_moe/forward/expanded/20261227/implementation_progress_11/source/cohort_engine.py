"""Synthetic-testable additive cohorts on one causal clock; no network or orders."""
import math,re
from account import Account
from features import Clock

class CohortEngine:
 def __init__(self,models,mean,std,restored=None):
  self.models=models;self.clock=Clock(mean,std);self.last=None;self.missed=0;self.decisions=0;self.faulted=False;self.pending={};self.cohorts={}
  if restored is not None:
   if set(restored)!={'timestamp_ms','missed','decisions','faulted','pending','cohorts'} or type(restored['faulted']) is not bool or any(type(restored[k]) is not int or restored[k]<0 for k in ('missed','decisions')):raise ValueError('invalid cohort checkpoint')
   self.last=restored['timestamp_ms'];self.missed=restored['missed'];self.decisions=restored['decisions'];self.faulted=restored['faulted']
   for cid,c in restored['cohorts'].items():
    if not isinstance(cid,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',cid) or not c['roster'] or len(set(c['roster']))!=len(c['roster']) or type(c['t0']) is not int or self.last is None or c['t0']>self.last:raise ValueError('invalid active cohort')
    self.cohorts[cid]={'roster':tuple(c['roster']),'t0':c['t0'],'accounts':{k:Account.from_dict(v) for k,v in c['accounts'].items()}}
    if set(self.cohorts[cid]['accounts'])!=set(c['roster']) or any(a.last_ms!=self.last for a in self.cohorts[cid]['accounts'].values() if not a.halted):raise ValueError('incompatible cohort checkpoint')
   for cid,roster in restored['pending'].items():
    if not isinstance(cid,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',cid) or cid in self.cohorts or not isinstance(roster,list) or not roster or len(set(roster))!=len(roster) or any(not isinstance(x,str) or not x for x in roster):raise ValueError('invalid pending cohort')
    self.pending[cid]=list(roster)
 def arm(self,cid,roster):
  roster=tuple(roster)
  if self.faulted or not isinstance(cid,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',cid) or cid in self.pending or cid in self.cohorts or not roster or len(set(roster))!=len(roster) or any(not isinstance(x,str) or not x for x in roster):raise ValueError('invalid or duplicate cohort')
  self.pending[cid]=list(roster)
 def snapshot(self):
  return {'timestamp_ms':self.last,'missed':self.missed,'decisions':self.decisions,'faulted':self.faulted,'pending':{k:list(v) for k,v in self.pending.items()},'cohorts':{cid:{'roster':list(c['roster']),'t0':c['t0'],'accounts':{k:a.to_dict() for k,a in c['accounts'].items()}} for cid,c in self.cohorts.items()}}
 def tick(self,t,quote,wall,allow_new=True):
  if self.last is not None and t<=self.last:raise ValueError('nonmonotone slot')
  if self.last is not None and t>self.last+100:self.missed+=(t-self.last)//100-1
  if quote is None:self.missed+=1
  row=self.clock.tick(t,quote);self.last=t;action=None;pred={};intents={};enroll=[]
  if row is not None and not self.faulted:
   try:
    output=self.models.infer(row);pred=output['predictions'];required={k for c in self.cohorts.values() for k in c['roster']}|{k for roster in self.pending.values() for k in roster}
    if not required<=set(pred):raise ValueError('cohort model missing')
    q=output['state']
    if len(q)!=6 or any(not math.isfinite(float(x)) or float(x)<0 for x in q) or abs(sum(q)-1)>1e-12 or any(isinstance(pred[k]['call'],bool) or pred[k]['call'] not in (-1,0,1) for k in required):raise ValueError('invalid cohort prediction')
    for cid,c in self.cohorts.items():intents[cid]={k:(pred[k]['call'] if not a.halted and not a.position and not a.pending_side and not a.pending_reason and a.gap_ms is None else 0) for k,a in c['accounts'].items()}
    for cid,roster in self.pending.items():intents[cid]={k:pred[k]['call'] for k in roster}
    prepared={cid:{'roster':tuple(roster),'t0':t,'accounts':{k:Account(10000.) for k in roster}} for cid,roster in self.pending.items()} if allow_new else {};features={k:(v.tolist() if hasattr(v,'tolist') else v) for k,v in row.items()};selected={k:pred[k] for k in required}
    finished=int(wall());ontime=t<=finished<t+100 and bool(allow_new);enroll=list(prepared) if ontime else []
    action={'timestamp_ms':t,'finished_ms':finished,'on_time':ontime,'risk_allowed':bool(allow_new),'state':output['state'],'state_reset':output['state_reset'],'heads':output.get('heads'),'economic_heads':output.get('economic_heads'),'features':features,'predictions':selected,'prepared_entry_intents':intents,'enrolled':enroll}
    if ontime:
     self.cohorts.update(prepared)
     for cid in enroll:del self.pending[cid]
    self.decisions+=1
   except Exception as exc:
    self.faulted=True;action={'timestamp_ms':t,'finished_ms':int(wall()),'on_time':False,'risk_allowed':False,'error_type':type(exc).__name__,'predictions':{},'enrolled':[]}
  events=[];mid=quote['mid'] if quote is not None else None
  for cid,c in self.cohorts.items():
   for key,account in c['accounts'].items():
    if account.halted:continue
    call=pred[key]['call'] if action is not None and action['on_time'] else None
    for event in account.step(t,mid,call):events.append({'cohort':cid,'account':key,**event})
  return action,events
