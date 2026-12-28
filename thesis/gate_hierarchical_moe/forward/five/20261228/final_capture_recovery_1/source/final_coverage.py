"""Validate compact final-decision and session metadata, not market prices."""
import json
from datetime import datetime

def summarize(cutoff,rows,minutes,sessions,events,missed):
 if type(cutoff) is not int or cutoff<0 or type(missed) is not int or missed<0 or not isinstance(rows,list) or len(rows)!=18:raise ValueError('invalid coverage inputs')
 firsts={r.get('first_decision_utc') for r in rows}
 if len(firsts)!=1:raise ValueError('first-decision timestamps differ')
 first=next(iter(firsts));first_ms=None if first is None else round(datetime.fromisoformat(first).timestamp()*1000)
 if first_ms is not None and (first_ms<0 or first_ms>cutoff):raise ValueError('invalid first-decision time')
 ontime=[];previous=-1
 for row in minutes:
  if not isinstance(row,dict) or set(row)!={'t','finished_ms','on_time'}:raise ValueError('invalid minute metadata')
  t=row['t'];finished=row['finished_ms'];on=row['on_time']
  if type(t) is not int or t%60000 or t<=previous or t>cutoff or type(finished) is not int or type(on) is not bool or on!=(t<=finished<t+100):raise ValueError('minute chronology or deadline differs')
  previous=t
  if on:ontime.append(t)
 if (first_ms is None)!=(not ontime) or (ontime and ontime[0]!=first_ms):raise ValueError('first on-time decision differs')
 open_pids={};unmatched_starts=0;unmatched_stops=0;last=-1
 if not isinstance(sessions,list) or not sessions:raise ValueError('missing final session history')
 for row in sessions:
  if not isinstance(row,dict) or set(row)!={'t','pid','event'}:raise ValueError('invalid session metadata')
  t=row['t'];pid=row['pid'];event=row['event']
  if type(t) is not int or t<last or type(pid) is not int or pid<=0 or event not in ('start','stop'):raise ValueError('invalid session chronology')
  last=t
  if event=='start':
   if pid in open_pids:unmatched_starts+=1
   open_pids[pid]=t
  elif pid in open_pids:del open_pids[pid]
  else:unmatched_stops+=1
 if sessions[-1]['event']!='stop' or sessions[-1]['t']<cutoff or sessions[-1]['pid'] in open_pids:raise ValueError('clean final session stop is not recorded')
 gaps=[]
 for item in events:
  if not isinstance(item,list) or len(item)!=3:raise ValueError('invalid event record')
  ev=json.loads(item[2])
  if ev.get('event')=='gap_start':gaps.append(ev.get('t'))
 if any(type(t) is not int for t in gaps):raise ValueError('invalid gap timestamp')
 return {'status':'partial_final_coverage_only','first_decision_utc':first,'cutoff_ms':cutoff,'elapsed_seconds':None if first_ms is None else (cutoff-first_ms)/1000,'recorded_decisions':len(minutes),'on_time_decisions':len(ontime),'late_or_unavailable_decisions':len(minutes)-len(ontime),'missed_slots':missed,'recorded_account_gap_events':len(gaps),'distinct_gap_event_times':len(set(gaps)),'session_records':len(sessions),'unmatched_starts':unmatched_starts+len(open_pids),'unmatched_stops':unmatched_stops,'final_session_stop_ms':sessions[-1]['t'],'limitations':['Outage causes and complete fine-grid continuity were not independently classified.','Session and minute metadata are derived from the captured journal transaction, not independently authenticated retirement.']}
