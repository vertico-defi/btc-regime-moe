"""Read-only additive amendment provenance audit, including appended feed logs."""
import hashlib,json,sqlite3,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import duration_amendment as a
from verify_pilot_recovery import assessment_check,audit_rejected_session,verify_process_events
def verify(folder):
 folder=a.original.safe_folder(folder);p=folder/a.RECEIPT;d=json.loads(p.read_text());e=d['rejected_attempt_evidence']
 if d['status']!='approved_duration_only_120_minute_pilot' or d['duration_seconds']!=7200 or d['original_plan_sha256']!=a.sha(folder/'plan.json'):raise ValueError('amendment identity changed')
 if d['source_sha256']!={n:a.sha(HERE/n) for n in a.SOURCES} or d['original_source_sha256']!={n:a.sha(HERE/n) for n in a.original.SOURCES}:raise ValueError('amendment or original source changed')
 tests=a.ROOT/'DURATION_AMENDMENT_TESTS_V4.json'
 if a.sha(tests)!=d['tests_receipt_sha256'] or json.loads(tests.read_text()).get('source_sha256')!=d['source_sha256']:raise ValueError('amendment test receipt changed')
 first=e['first_session'];assessment=folder/('assessment_'+first+'.json');assessment_check(json.loads(assessment.read_text()),first)
 if a.sha(assessment)!=e['first_assessment_sha256']:raise ValueError('first assessment changed')
 feed=folder/'feed_events.jsonl'
 if feed.is_symlink():raise ValueError('unsafe feed event log')
 digest=hashlib.sha256();matches=[]
 with feed.open('rb') as f:
  for i,line in enumerate(f,1):
   digest.update(line)
   if digest.hexdigest()==e['feed_events_sha256']:matches.append(i)
 if len(matches)!=1:raise ValueError('sealed feed-event prefix not found uniquely')
 db=sqlite3.connect((folder/'paper.sqlite3').as_uri()+'?mode=ro',uri=True,timeout=5);db.execute('PRAGMA query_only=ON')
 try:
  row=db.execute('SELECT id,started_ms,previous_checkpoint,first_slot,ended_ms,final_checkpoint,clean FROM sessions WHERE id=?',(e['rejected_session']['session'],)).fetchone()
  if row is None or audit_rejected_session(db,folder,row)!=e['rejected_session']:raise ValueError('rejected attempt evidence changed')
  verify_process_events(folder,[first,row[0]])
 finally:db.close()
 return {'status':'pass_duration_amendment_provenance_only','receipt_sha256':a.sha(p),'pre_retry_feed_prefix_lines':matches[0],'rejected_session':row[0],'limitations':['Does not verify the ongoing pilot or authorize production.','The original independent recovery audit remains required after the retry closes.']}
if __name__=='__main__':print(json.dumps(verify(sys.argv[1]),indent=2))
