"""Read-only local pilot checks; never a production-enrollment certificate."""
import fcntl,hashlib,json,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
from audit_pilot_feed import audit
from dashboard_fixture import open_database
from storage_monitor import protected_reserve,project,sample
from verify_pilot_replay import verify

def rows(path):return [json.loads(x) for x in path.read_text().splitlines()]
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for block in iter(lambda:f.read(1048576),b''):h.update(block)
 return h.hexdigest()
def still_same_process(pid,ticks):
 try:
  fields=(Path('/proc')/str(pid)/'stat').read_text().rsplit(')',1)[1].split();return int(fields[19])==ticks
 except (OSError,ValueError,IndexError):return False

def assess(folder,drain_bytes):
 folder=Path(folder).absolute();base=ROOT/'pilot'
 if base not in folder.parents or folder.resolve()!=folder:raise ValueError('only the isolated pilot may be assessed')
 lock_path=folder/'writer.lock'
 if lock_path.is_symlink():raise ValueError('unsafe lock')
 with lock_path.open('r+') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  replay=verify(folder);db=open_database(folder)
  try:
   sessions=db.execute('SELECT id,started_ms,previous_checkpoint,first_slot,ended_ms,final_checkpoint,clean FROM sessions WHERE first_slot IS NOT NULL ORDER BY first_slot').fetchall()
   if len(sessions)<2 or any(s[4] is None or s[6]!=1 or s[3]<s[1]//100*100 or s[5] is None for s in sessions):raise ValueError('pilot needs two clean stopped sessions')
   feed=rows(folder/'feed_events.jsonl');resets=[x['utc_ms'] for x in feed if x['event'] in ('subscribed','reconnect')]
   if sum(x['event']=='subscribed' for x in feed)<2:raise ValueError('missing public subscriptions')
   quote_check=audit(db.execute('SELECT t,exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size FROM ticks ORDER BY t'),resets)
  finally:db.close()
  process=rows(folder/'process_events.jsonl');identities=set()
  for sid,_,_,_,_,_,_ in sessions:
   starts=[x for x in process if x.get('session_id')==sid and x.get('event')=='start'];exits=[x for x in process if x.get('session_id')==sid and x.get('event')=='loop_exit' and x.get('normal_drain') is True]
   if len(starts)!=1 or len(exits)!=1 or (starts[0]['pid'],starts[0]['start_ticks'])!=(exits[0]['pid'],exits[0]['start_ticks']):raise ValueError('missing clean process exit evidence')
   ident=(starts[0]['pid'],starts[0]['start_ticks'])
   if still_same_process(*ident):raise ValueError('pilot process still exists')
   identities.add(ident)
  if len(identities)<2:raise ValueError('restart must use a distinct process identity')
  health=rows(folder/'operational_health.jsonl');counters=set();legacy=set();reserve=protected_reserve()
  for _,start,_,_,end,_,_ in sessions:
   selected=[x for x in health if start-1000<=x['utc_ms']<=end+1000]
   if not selected or selected[0]['utc_ms']-start>5000 or end-selected[-1]['utc_ms']>5000 or any(b['utc_ms']-a['utc_ms']>5000 for a,b in zip(selected,selected[1:])):raise ValueError('missing operational health coverage')
   for row in selected:
    s=row['sample'];counters.add((row['legacy_missed'],row['legacy_reconnects']));legacy.add((s.get('monitor_pid'),s.get('monitor_start_ticks')))
    if row['alerts'] or s.get('warnings') or s.get('monitor_count')!=1 or s.get('service_state')!='active' or s.get('panel_age_s') is None or not 0<=s['panel_age_s']<=3 or s.get('free_bytes',0)<reserve or s.get('mem_available_kib',0)<2*1024**2:raise ValueError('legacy or resource guard alert')
  if len(counters)!=1 or len(legacy)!=1 or next(iter(legacy))[0] in (None,0):raise ValueError('legacy identity or operational counters changed')
  storage=rows(folder/'storage.jsonl');storage.append(sample(folder))
  if len(storage)<2 or type(drain_bytes) is not int or drain_bytes<max(x['pilot_database_bytes'] for x in storage):raise ValueError('drain allowance must cover observed database peak')
  capacity=project(storage,drain_bytes)
  if not capacity['measurement_sufficient'] or not capacity['margin_24h']:raise ValueError('pilot lacks measured 24-hour disk margin')
  names=('plan.json','paper.sqlite3','operational_health.jsonl','feed_events.jsonl','process_events.jsonl','storage.jsonl');fingerprints={}
  for name in names:
   path=folder/name
   if path.is_symlink() or not path.is_file():raise ValueError('missing or unsafe pilot evidence '+name)
   fingerprints[name]=sha(path)
  for name in ('paper.sqlite3-wal',):
   path=folder/name
   if path.is_symlink():raise ValueError('unsafe pilot database companion')
   if path.is_file():fingerprints[name]=sha(path)
  code={name:sha(HERE/name) for name in ('assess_pilot.py','verify_pilot_replay.py','audit_pilot_feed.py','storage_monitor.py')}
  return {'status':'pilot_local_journal_and_protection_checks_pass','replay':replay,'feed':quote_check,'sessions':len(sessions),'distinct_processes':len(identities),'legacy_identity':next(iter(legacy)),'storage':capacity,'evidence_sha256':fingerprints,'assessment_code_sha256':code,'limitations':['Does not independently certify the terminal dashboard, historical per-policy coverage, full enrollment plan or publication.','This is not a production-enrollment certificate.']}

if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit('usage: assess_pilot.py PILOT_DIRECTORY DRAIN_ALLOWANCE_BYTES')
 print(json.dumps(assess(sys.argv[1],int(sys.argv[2])),sort_keys=True,allow_nan=False))
