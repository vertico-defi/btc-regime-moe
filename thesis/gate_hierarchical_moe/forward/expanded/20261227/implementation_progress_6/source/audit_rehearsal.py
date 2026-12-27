"""Independently inspect a completed isolated synthetic load rehearsal."""
import hashlib,json,math,os,sqlite3,sys,zlib
from pathlib import Path
from urllib.parse import quote
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
 receipt_path=ROOT/'receipts/PARTIAL_1000_STRESS_REVISED.json';r=json.loads(receipt_path.read_text())
 if r.get('status')!='pass_revised_synthetic_stress_only' or r.get('scope')!='synthetic_only':raise ValueError('missing revised synthetic stress receipt')
 for name,digest in r['source_sha256'].items():
  path=(ROOT/name).absolute()
  if ROOT not in path.parents or path.resolve()!=path or sha(path)!=digest:raise ValueError('rehearsal source binding: '+name)
 folder=Path(r['fixture']).absolute();base=ROOT/'tmp/synthetic'
 if base not in folder.parents or folder.resolve()!=folder:raise ValueError('unsafe fixture path')
 db=sqlite3.connect('file:'+quote(str(folder/'paper.sqlite3'),safe='/')+'?mode=ro',uri=True)
 try:
  db.execute('BEGIN')
  if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('synthetic journal integrity')
  counts={k:db.execute('SELECT count(*) FROM '+k).fetchone()[0] for k in ('ticks','decisions','events')}
  if counts!=r['sqlite_counts'] or counts['ticks']!=r['slot_count'] or counts['decisions']<1000:raise ValueError('rehearsal count mismatch')
  signatures=json.loads(db.execute("SELECT v FROM meta WHERE k='signature'").fetchone()[0]);checkpoint=json.loads(zlib.decompress(db.execute("SELECT v FROM meta WHERE k='checkpoint'").fetchone()[0]))
  if signatures.get('scope')!='synthetic' or len(checkpoint['accounts'])!=639:raise ValueError('synthetic scope or roster mismatch')
  roster=set(checkpoint['accounts']);readiness=[]
  for t,payload in db.execute('SELECT t,payload FROM decisions ORDER BY t'):
   action=json.loads(zlib.decompress(payload));elapsed=action['finished_ms']-t
   if action.get('timestamp_ms')!=t or not action.get('on_time') or not action.get('risk_allowed') or not 0<=elapsed<100 or set(action['predictions'])!=roster or set(action['prepared_entry_intents'])!=roster:raise ValueError('decision deadline or simultaneous roster mismatch')
   q=action['state']
   if len(q)!=6 or any(not math.isfinite(x) or x<0 for x in q) or abs(sum(q)-1)>1e-12:raise ValueError('invalid synthetic filtered state')
   readiness.append(elapsed)
  sessions=db.execute('SELECT started_ms,previous_checkpoint,first_slot,ended_ms,final_checkpoint,clean FROM sessions ORDER BY first_slot').fetchall()
  if len(sessions)<2 or any(x[2] is None or x[3] is None or x[4] is None or x[5]!=1 for x in sessions):raise ValueError('incomplete synthetic restart records')
  if db.execute('SELECT count(*) FROM daily_marks').fetchone()[0]<639:raise ValueError('missing synthetic midnight marks')
 finally:db.close()
 viewer=folder/'synthetic_dashboard.log';seen=0;last=None
 with viewer.open() as f:
  for line in f:
   row=json.loads(line)
   if row.get('scope')!='PRELIMINARY SYNTHETIC VIEWER' or row.get('accounts')!=639:raise ValueError('viewer scope or account mismatch')
   if last is not None and row['timestamp_ms']<last:raise ValueError('viewer clock regressed')
   last=row['timestamp_ms'];seen+=1
 if seen<2:raise ValueError('viewer did not remain open')
 q=np.asarray(readiness);result={'status':'pass_independent_synthetic_rehearsal_audit_only','scope':'synthetic_only','stress_receipt_sha256':sha(receipt_path),'counts':counts,'accounts':len(roster),'sessions':len(sessions),'viewer_samples':seen,'readiness_p50_ms':float(np.quantile(q,.5)),'readiness_p95_ms':float(np.quantile(q,.95)),'readiness_p99_ms':float(np.quantile(q,.99)),'readiness_max_ms':int(q.max()),'tick_over_100ms_reported':r['tick_over_100ms'],'limitations':['Total batch and tick timing samples are summarized by the worker rather than stored individually; this audit independently checks recorded readiness timestamps only.','Periodic restart downtime is outside the per-tick timing measurement.','Not a live pilot, production dashboard or complete enrollment certificate.']};out=ROOT/'receipts/PARTIAL_REVISED_AUDIT.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({k:v for k,v in result.items() if k!='limitations'}),flush=True)
if __name__=='__main__':main()
