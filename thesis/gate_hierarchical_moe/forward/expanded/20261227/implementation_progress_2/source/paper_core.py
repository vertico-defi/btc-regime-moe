"""Synthetic-testable common-clock paper state machine; not a service launcher."""
from account import Account
from features import Clock

class Engine:
 def __init__(self,models,roster,mean,std,restored=None):
  self.models=models;self.roster=tuple(roster)
  if not self.roster or len(set(self.roster))!=len(self.roster):raise ValueError('invalid roster')
  self.clock=Clock(mean,std);self.accounts={k:Account(10000.) for k in self.roster};self.last=None;self.missed=0;self.decisions=0;self.faulted=False
  if restored is not None:
   if set(restored['accounts'])!=set(self.roster):raise ValueError('incompatible roster')
   self.accounts={k:Account.from_dict(v) for k,v in restored['accounts'].items()};self.last=restored['timestamp_ms'];self.missed=restored['missed'];self.decisions=restored['decisions'];self.faulted=restored['faulted']
   if any(a.last_ms!=self.last for a in self.accounts.values() if not a.halted):raise ValueError('account clock mismatch')
 def snapshot(self):return {'timestamp_ms':self.last,'missed':self.missed,'decisions':self.decisions,'faulted':self.faulted,'accounts':{k:v.to_dict() for k,v in self.accounts.items()}}
 def tick(self,t,quote,wall,allow_new=True):
  if self.last is not None and t<=self.last:raise ValueError('nonmonotone slot')
  if self.last is not None and t>self.last+100:self.missed+=(t-self.last)//100-1
  if quote is None:self.missed+=1
  row=self.clock.tick(t,quote);self.last=t;action=None;pred={}
  if row is not None and not self.faulted:
   try:
    out=self.models.infer(row);all_predictions=out['predictions']
    if not set(self.roster)<=set(all_predictions):raise ValueError('candidate roster missing a policy')
    pred={k:all_predictions[k] for k in self.roster};intents={k:(pred[k]['call'] if not a.halted and not a.position and not a.pending_side and not a.pending_reason and a.gap_ms is None else 0) for k,a in self.accounts.items()};finished=int(wall());ontime=t<=finished<t+100 and bool(allow_new);self.decisions+=1
    features={k:(v.tolist() if hasattr(v,'tolist') else v) for k,v in row.items()};action={'timestamp_ms':t,'finished_ms':finished,'on_time':ontime,'risk_allowed':bool(allow_new),'state':out['state'],'state_reset':out['state_reset'],'heads':out.get('heads'),'economic_heads':out.get('economic_heads'),'features':features,'predictions':pred,'prepared_entry_intents':intents}
   except Exception as exc:
    self.faulted=True;action={'timestamp_ms':t,'finished_ms':int(wall()),'on_time':False,'risk_allowed':False,'error_type':type(exc).__name__,'predictions':{}}
  events=[];mid=quote['mid'] if quote is not None else None
  for key,account in self.accounts.items():
   if account.halted:continue
   call=pred[key]['call'] if action is not None and action['on_time'] else None
   for event in account.step(t,mid,call):events.append({'account':key,**event})
  return action,events
