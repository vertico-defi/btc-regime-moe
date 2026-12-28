"""Additive two-hour pilot amendment; no feed or service controls."""
import contextlib,fcntl,hashlib,json,os,sqlite3,time
from pathlib import Path
import pilot_entry_five as original
from verify_pilot_recovery import assessment_check,audit_rejected_session,sessions_check,verify_process_events
ROOT=Path(__file__).resolve().parents[1];HERE=ROOT/'src';RECEIPT='DURATION_AMENDMENT_V1.json'
SOURCES=('duration_amendment.py','pilot_entry_five_v2.py','pilot_supervisor_five_v2.py','test_duration_amendment.py','run_duration_tests.py','verify_pilot_recovery.py')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def evidence(folder,require_stopped=True):
 folder=original.safe_folder(folder);state=json.loads((ROOT/'pilot/supervisor.json').read_text())
 if (require_stopped and (state.get('status')!='pilot_supervisor_stopped_for_review' or state.get('worker_pid') is not None)) or len(state.get('completed_sessions',[]))!=1 or Path(state.get('folder',''))!=folder:raise ValueError('original pilot is not stopped after one accepted session')
 if require_stopped:
  if state.get('returncode')!=0 or state.get('reason')!='verification command failed: '+str(HERE/'assess_pilot_five.py'):raise ValueError('rejection was not a clean session failing independent assessment')
  pid=state.get('supervisor_pid')
  if type(pid) is not int or pid<=0:raise ValueError('original supervisor identity missing')
  ident=original.guard4b.identity(pid)
  if ident is not None and ident.get('state') not in ('Z','X'):raise ValueError('original supervisor is still alive')
 first=state['completed_sessions'][0];ap=folder/('assessment_'+first+'.json');assessment_check(json.loads(ap.read_text()),first)
 db=sqlite3.connect((folder/'paper.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=5);db.execute('PRAGMA query_only=ON')
 try:
  rows=db.execute('SELECT id,started_ms,previous_checkpoint,first_slot,ended_ms,final_checkpoint,clean FROM sessions ORDER BY started_ms,id').fetchall()
  if len(rows)!=2 or rows[0][0]!=first or any(r[-1]!=1 for r in rows) or rows[1][2]!=rows[0][5] or rows[1][3]<=rows[0][5]:raise ValueError('original accepted/rejected checkpoint chain incomplete')
  sessions_check(rows,[first,rows[1][0]]);verify_process_events(folder,[r[0] for r in rows])
  rejected=audit_rejected_session(db,folder,rows[1])
 finally:db.close()
 return {'first_session':first,'first_assessment_sha256':sha(ap),'rejected_session':rejected,'original_plan_sha256':sha(folder/'plan.json'),'feed_events_sha256':sha(folder/'feed_events.jsonl')}
def capacity(folder):
 report=original.evaluate()
 if report['status']!='pilot_preflight_pass_pending_independent_review':raise ValueError('unchanged pilot capacity preflight failed')
 rows=[json.loads(line) for line in (Path(folder)/'storage.jsonl').read_text().splitlines()]
 rates=[max(0,(b['pilot_database_bytes']-a['pilot_database_bytes'])*1000/(b['wall_ms']-a['wall_ms'])) for a,b in zip(rows,rows[1:]) if b['wall_ms']>a['wall_ms']]
 if len(rates)<30:raise ValueError('insufficient observed pilot storage samples')
 estimate=int(max(rates)*2*7200+1)
 if estimate>report['synthetic_own_operating_allowance_bytes']:raise ValueError('two-hour pilot exceeds existing own-storage allowance')
 return {'duration_seconds':7200,'observed_samples':len(rows),'double_max_positive_sample_growth_for_2h_bytes':estimate,'own_allowance_bytes':report['synthetic_own_operating_allowance_bytes'],'total_required_bytes':report['required_free_bytes'],'free_bytes':report['free_bytes'],'limitations':['Observed rates and existing 24-hour allowances are engineering bounds, not guaranteed maximums.','Existing reserve and continuous worker drain guard remain unchanged.']}
def verify(folder):
 folder=original.safe_folder(folder);p=folder/RECEIPT
 if p.is_symlink() or not p.is_file():raise ValueError('missing duration amendment receipt')
 d=json.loads(p.read_text())
 if d.get('status')!='approved_duration_only_120_minute_pilot' or d.get('duration_seconds')!=7200 or d.get('original_plan_sha256')!=original.sha(folder/'plan.json') or d.get('source_sha256')!={n:sha(HERE/n) for n in SOURCES}:raise ValueError('duration amendment source or plan binding mismatch')
 for name,digest in d.get('original_source_sha256',{}).items():
  if name not in original.SOURCES or sha(HERE/name)!=digest:raise ValueError('original source changed')
 if set(d.get('original_source_sha256',{}))!=set(original.SOURCES):raise ValueError('incomplete original source binding')
 tests=ROOT/'DURATION_AMENDMENT_TESTS_V4.json'
 if sha(tests)!=d.get('tests_receipt_sha256') or json.loads(tests.read_text()).get('source_sha256')!=d['source_sha256'] or json.loads(tests.read_text()).get('status')!='pass_duration_amendment_synthetic_tests_only':raise ValueError('duration amendment test binding mismatch')
 if d.get('rejected_attempt_evidence')!=evidence(folder,False):raise ValueError('rejected attempt evidence changed')
 original.check_plan(folder);capacity(folder)
 return d
def seal(folder):
 folder=original.safe_folder(folder);p=folder/RECEIPT
 with contextlib.ExitStack() as stack:
  for path in (ROOT/'pilot/supervisor.lock',folder/'launch.lock',folder/'writer.lock'):
   fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW);lock=stack.enter_context(os.fdopen(fd,'r'));fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  info=evidence(folder);cap=capacity(folder);original.check_plan(folder);tests=ROOT/'DURATION_AMENDMENT_TESTS_V4.json';test=json.loads(tests.read_text());sources={n:sha(HERE/n) for n in SOURCES}
  if test.get('status')!='pass_duration_amendment_synthetic_tests_only' or test.get('source_sha256')!=sources:raise ValueError('duration amendment tests are missing or stale')
  data={'status':'approved_duration_only_120_minute_pilot','approved_by':'user request in current conversation','utc_ns':time.time_ns(),'duration_seconds':7200,'original_plan_sha256':info['original_plan_sha256'],'original_source_sha256':{n:sha(HERE/n) for n in original.SOURCES},'source_sha256':sources,'tests_receipt_sha256':sha(tests),'rejected_attempt_evidence':info,'capacity_check':cap,'unchanged_acceptance':['18001 consecutive causal valid observations','complete chronological feature history','original quote freshness','three consecutive on-time joint decisions','independent prediction reconstruction','recovery and accounting verification']}
  fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
  with os.fdopen(fd,'w') as f:json.dump(data,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 return data
