"""Independently verify completed isolated pilot sessions; never starts trading."""
import contextlib,fcntl,hashlib,json,os,sqlite3,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def sessions_check(rows,expected):
 if len(expected)!=2 or len(set(expected))!=2 or len(rows)!=2:raise ValueError('exactly two distinct pilot sessions required')
 a,b=rows
 if [a[0],b[0]]!=expected:raise ValueError('pilot session identities or chronology differ')
 for row in rows:
  sid,started,previous,first,ended,final,clean=row
  if clean!=1 or any(type(x) is not int for x in (started,first,ended,final)) or ended<started or final<first:raise ValueError('incomplete pilot session '+str(sid))
 if a[2] is not None or b[2]!=a[5] or b[3]<=a[5] or b[1]<a[4]:raise ValueError('pilot restart checkpoint mismatch')
 return {'first_final_checkpoint':a[5],'restart_previous_checkpoint':b[2],'restart_first_slot':b[3],'final_checkpoint':b[5]}
def assessment_check(doc,sid):
 if doc.get('status')!='pass_pilot_data_reconstruction_only' or doc.get('session')!=sid or doc.get('warmup_slots')!=18001 or doc.get('longest_on_time_streak',0)<3 or doc.get('independent_scalar_oracle_policies')!=5 or doc.get('first_next_slot_intents_checked')!=5:raise ValueError('pilot independent assessment incomplete '+sid)
def verify_process_events(folder,ids):
 path=folder/'process_events.jsonl'
 if path.is_symlink():raise ValueError('unsafe process event log')
 events=[json.loads(line) for line in path.read_text().splitlines()]
 for sid in ids:
  starts=[x for x in events if x.get('session_id')==sid and x.get('event')=='start'];ends=[x for x in events if x.get('session_id')==sid and x.get('event')=='loop_exit']
  if len(starts)!=1 or len(ends)!=1 or ends[0].get('normal_drain') is not True:raise ValueError('missing clean worker lifecycle '+str(sid))
  start=starts[0]
  if (start.get('pid'),start.get('start_ticks'))!=(ends[0].get('pid'),ends[0].get('start_ticks')) or type(start.get('pid')) is not int or type(start.get('start_ticks')) is not int:raise ValueError('worker identity mismatch')
  try:stat=(Path('/proc')/str(start['pid'])/'stat').read_text();ticks=int(stat.rsplit(')',1)[1].split()[19])
  except FileNotFoundError:continue
  if ticks==start['start_ticks']:raise ValueError('pilot worker has not been reaped '+str(sid))
def main(synthetic=False):
 if type(synthetic) is not bool:raise ValueError('invalid verification scope')
 state=json.loads((ROOT/'pilot/supervisor.json').read_text())
 if state.get('status')!='pilot_reconstruction_complete_independent_oracle_and_production_pending' or state.get('worker_pid') is not None:raise ValueError('pilot supervisor not finished')
 folder=Path(state['folder']).absolute()
 if folder.parent!=ROOT/'pilot' or folder.resolve()!=folder or folder.is_symlink():raise ValueError('unsafe pilot folder')
 ids=state.get('completed_sessions',[]);dbpath=folder/'paper.sqlite3'
 if dbpath.is_symlink():raise ValueError('unsafe journal')
 verify_process_events(folder,ids)
 with contextlib.ExitStack() as stack:
  for name in ('launch.lock','writer.lock'):
   fd=os.open(folder/name,os.O_RDONLY|os.O_NOFOLLOW);lock=stack.enter_context(os.fdopen(fd,'r'));fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  db=sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True,timeout=5);stack.callback(db.close);db.execute('PRAGMA query_only=ON');db.execute('BEGIN')
  if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('pilot integrity check failed')
  chain=sessions_check(db.execute('SELECT id,started_ms,previous_checkpoint,first_slot,ended_ms,final_checkpoint,clean FROM sessions ORDER BY started_ms,id').fetchall(),ids)
  receipts={}
  for sid in ids:
   p=folder/('assessment_'+sid+'.json');assessment_check(json.loads(p.read_text()),sid);receipts[p.name]=sha(p)
  dashboard=folder/'DASHBOARD_ISOLATION.json';d=json.loads(dashboard.read_text())
  if d.get('status')!='pass_pilot_dashboard_isolation_only' or d.get('after_slot_ms',0)<=d.get('before_slot_ms',0) or d.get('accepted_messages_after',0)<=d.get('accepted_messages_before',0):raise ValueError('pilot dashboard isolation evidence failed')
  receipts[dashboard.name]=sha(dashboard)
  out={'status':'pass_synthetic_pilot_recovery_only' if synthetic else 'pass_pilot_recovery_evidence_only','session_count':2,'chain':chain,'worker_exit_and_locks_verified':True,'receipt_sha256':receipts,'limitations':['Verifies the two cleanly closed isolated sessions only.','Does not authorize production, resolve publisher dependencies, or verify system reboot persistence.']}
  path=folder/'PILOT_RECOVERY_INDEPENDENT.json';fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
  with os.fdopen(fd,'w') as f:json.dump(out,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(out),flush=True)
if __name__=='__main__':main()
