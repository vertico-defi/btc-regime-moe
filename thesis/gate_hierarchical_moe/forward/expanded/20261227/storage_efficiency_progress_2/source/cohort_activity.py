"""Read-only activity aggregates from the expansion's own account events."""
import json,zlib
from account import Account

def summarize(db,state):
 stats={key:{'entry_ms':None,'exposed_ms':0,'entries':0,'exits':0,'exit_reasons':{},'gaps':0,'cancelled_entries':0} for key in state['accounts']}
 for key,payload in db.execute('SELECT account,payload FROM events ORDER BY account,t,ordinal'):
  if key not in stats:raise ValueError('event for unknown account')
  event=json.loads(zlib.decompress(payload));s=stats[key];name=event['event'];t=event['t']
  if type(t) is not int or t%100:raise ValueError('invalid event timestamp')
  if name=='entry':
   if s['entry_ms'] is not None:raise ValueError('duplicate entry')
   s['entry_ms']=t;s['entries']+=1
  elif name=='exit':
   if s['entry_ms'] is None or t<s['entry_ms']:raise ValueError('exit without ordered entry')
   s['exposed_ms']+=t-s['entry_ms'];s['entry_ms']=None;s['exits']+=1;reason=event['reason'];s['exit_reasons'][reason]=s['exit_reasons'].get(reason,0)+1
  elif name=='gap_start':s['gaps']+=1
  elif name=='cancel_entry':s['cancelled_entries']+=1
 out={}
 for key,s in stats.items():
  cid,_=json.loads(key);start=state['cohort_index'][cid]['t0'];end=state['timestamp_ms']+100;a=Account.from_dict(state['accounts'][key]);open_t=s.pop('entry_ms')
  if (open_t is not None)!=bool(a.position) or s['entries']!=a.trades+abs(a.position) or s['exits']!=a.trades:raise ValueError('activity and account checkpoint disagree')
  if open_t is not None:
   if open_t>end:raise ValueError('entry after report time')
   s['exposed_ms']+=end-open_t
  elapsed=end-start
  if elapsed<=0 or not 0<=s['exposed_ms']<=elapsed:raise ValueError('invalid account exposure')
  s['exposure_fraction']=None if a.halted else s['exposed_ms']/elapsed
  s['exposure_includes_unmarked_gaps']=bool(s['gaps'])
  out[key]=s
 return out
