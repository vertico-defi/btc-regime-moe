"""Read-only aggregate pilot reconnect analysis; never outputs quote values."""
import datetime,json,sqlite3,statistics,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def utc(t):return datetime.datetime.fromtimestamp(t/1000,datetime.timezone.utc).isoformat()
def analyze(folder):
 folder=Path(folder).absolute()
 if folder.parent!=ROOT/'pilot' or folder.resolve()!=folder or folder.is_symlink():raise ValueError('unsafe pilot folder')
 events=[json.loads(line) for line in (folder/'feed_events.jsonl').open()]
 health=[json.loads(line) for line in (folder/'operational_health.jsonl').open()]
 db=sqlite3.connect((folder/'paper.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=5);db.execute('PRAGMA query_only=ON')
 try:
  db.execute('BEGIN'); sessions=db.execute('SELECT id,started_ms,first_slot,ended_ms,final_checkpoint,clean FROM sessions ORDER BY started_ms').fetchall()
  end=db.execute('SELECT max(t) FROM ticks').fetchone()[0]
  out=[];sub=None
  for event in events:
   t=event['utc_ms']
   if event['event']=='subscribed':sub=t;continue
   if event['event']!='reconnect':continue
   rows=db.execute('SELECT t,exchange_ms,receive_ms FROM ticks WHERE t BETWEEN ? AND ? ORDER BY t',(t-1800100,min(t+2000,end))).fetchall()
   valid=[r for r in rows if r[1] is not None and r[2] is not None and r[1]<=r[2]<=r[0] and r[0]-r[1]<=2000]
   pre=[r for r in valid if r[0]<=t]; last=pre[-1] if pre else None
   streak=0;expected=None
   for row in reversed(rows):
    if row[0]>t:continue
    if expected is not None and row[0]!=expected:break
    if row[1] is None or row[2] is None or not(row[1]<=row[2]<=row[0] and row[0]-row[1]<=2000):break
    streak+=1;expected=row[0]-100
   near=[r for r in rows if abs(r[0]-t)<=2000]; recent=[r[2]-r[1] for r in valid if t-60000<=r[0]<=t]
   nearby=[x for x in health if abs(x['utc_ms']-t)<=5000]; nearest=min(nearby,key=lambda x:abs(x['utc_ms']-t)) if nearby else None
   sample=nearest.get('sample',{}) if nearest else {}
   out.append({'utc':utc(t),'utc_ms':t,'exception_type':event.get('error_type'),'exception_details':event.get('error_details','not recorded'),'connection_seconds':round((t-sub)/1000,3) if sub else None,'seconds_since_last_valid_received_quote':round((t-last[2])/1000,3) if last else None,'missing_or_invalid_clock_slots_within_2s':len([r for r in near if r not in valid]),'observed_clock_slots_within_2s':len(near),'rejected_feed_messages':'not recorded per reconnect','latency_previous_minute_ms':{'median':statistics.median(recent),'max':max(recent)} if recent else None,'valid_clock_streak_before_reconnect':streak,'warmup_progress_seconds_before_reconnect':round(min(streak,18001)/10,1),'nearby_guard_alerts':sorted({a for h in nearby for a in h.get('alerts',[])}),'clock_sync_evidence':'no clock alert in nearest 5 seconds' if nearby and not any('clock' in a for h in nearby for a in h.get('alerts',[])) else 'clock alert or no nearby record','legacy_reconnect_count':nearest.get('legacy_reconnects') if nearest else None,'resource_sample':{k:sample.get(k) for k in ('mem_available_kib','memory_psi','io_psi','swap_pages','free_bytes')},'cpu_pressure':'not recorded in pilot health samples'})
  active=sessions[-1] if sessions else None; rows=[]
  if active and active[2] is not None:rows=db.execute('SELECT t,exchange_ms,receive_ms FROM ticks WHERE t BETWEEN ? AND ? ORDER BY t',(active[2],end)).fetchall()
  streak=0;last=None;minutes=0;ineligible=0
  for t,x,r in rows:
   good=x is not None and r is not None and x<=r<=t and t-x<=2000
   streak=(streak+1 if last is not None and t-last==100 else 1) if good else 0;last=t
   if t%60000==0:
    minutes+=1
    if streak<18001:ineligible+=1
  prospect={'status':'no_history'}
  if sessions and sessions[0][2] is not None:
   start=sessions[0][2];allrows=db.execute('SELECT t,exchange_ms,receive_ms FROM ticks WHERE t BETWEEN ? AND ? ORDER BY t',(start,end));ready=set();streak=0;last=None
   for t,x,r in allrows:
    good=x is not None and r is not None and x<=r<=t and t-x<=2000
    streak=(streak+1 if last is not None and t-last==100 else 1) if good else 0;last=t
    if t%60000==0 and streak>=18001:ready.add(t)
   first=((start+1800000+59999)//60000)*60000;boundaries=list(range(first,end+1,60000));lost=sum(t not in ready for t in boundaries)
   prospect={'first_candidate_utc':utc(first),'candidate_minutes':len(boundaries),'unavailable_quote_history_minutes':lost,'percentage':round(100*lost/len(boundaries),2) if boundaries else None,'interpretation':'Quote-history availability after initial warm-up, including restart gaps and feed interruptions; excludes guard and inference failures and cannot attribute each loss to one cause.'}
  return {'status':'aggregate_read_only_diagnostic','reconnects':out,'latest_session':{'started_utc':utc(active[1]) if active else None,'first_slot_utc':utc(active[2]) if active and active[2] else None,'last_persisted_slot_utc':utc(end) if end else None,'observed_minute_boundaries':minutes,'without_18001_consecutive_valid_slots':ineligible,'percentage':round(100*ineligible/minutes,2) if minutes else None,'interpretation':'Includes initial warm-up and all interruptions; is not a trading-loss or sole-cause estimate.'},'prospective_quote_history_availability':prospect,'limitations':['Only persisted pilot clock slots are counted; rejected exchange messages and close codes were not logged per event.','No CPU pressure history, historical NTP offsets, network trace, or exchange close reason was recorded.','Repeated clock slots can contain the same public update; latency percentiles are slot-weighted.']}
 finally:db.close()
if __name__=='__main__':print(json.dumps(analyze(sys.argv[1]),indent=2))
