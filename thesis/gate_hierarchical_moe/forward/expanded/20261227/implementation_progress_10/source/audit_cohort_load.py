"""Independent, read-only audit of a completed synthetic cohort load."""
import hashlib,json,os,sqlite3,sys,zlib
from pathlib import Path
from urllib.parse import quote
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=ROOT/'receipts/PARTIAL_ADDITIVE_LOAD.json';r=json.loads(p.read_text());folder=Path(r['fixture']).absolute();base=ROOT/'tmp/synthetic'
 if r.get('status')!='pass_synthetic_additive_cohort_load_only' or r.get('scope')!='synthetic_only' or base not in folder.parents or folder.resolve()!=folder:raise ValueError('invalid synthetic load scope')
 for name,digest in r['source_sha256'].items():
  path=(ROOT/name).absolute()
  if ROOT not in path.parents or path.resolve()!=path or sha(path)!=digest:raise ValueError('load source changed: '+name)
 timing_path=folder/'timings.json'
 if sha(timing_path)!=r['timings_sha256']:raise ValueError('timing evidence changed')
 timing=json.loads(timing_path.read_text());items=timing['decisions'];durations=sorted(float(x['elapsed_ms']) for x in items)
 if len(items)<1000 or len(items)!=r['decision_count'] or any(not x['on_time'] or not 0<=x['ready_ms']<100 for x in items):raise ValueError('decision readiness mismatch')
 pos=(len(durations)-1)*.99;lo=int(pos);p99=durations[lo]+(durations[min(lo+1,len(durations)-1)]-durations[lo])*(pos-lo)
 if abs(p99-r['decision_p99_ms'])>1e-8 or abs(max(durations)-r['decision_max_ms'])>1e-8 or len(timing['tick_anomalies'])!=r['tick_over_100ms'] or timing['arm_ms']!=r['arm_ms']:raise ValueError('timing summary mismatch')
 path=folder/'paper.sqlite3'
 if path.is_symlink():raise ValueError('unsafe synthetic journal')
 db=sqlite3.connect('file:'+quote(str(path),safe='/')+'?mode=ro',uri=True)
 try:
  db.execute('BEGIN')
  if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('synthetic journal integrity')
  signature=json.loads(db.execute("SELECT v FROM meta WHERE k='signature'").fetchone()[0])
  if signature['scope']!='synthetic':raise ValueError('journal scope mismatch')
  state=json.loads(zlib.decompress(db.execute("SELECT v FROM meta WHERE k='checkpoint'").fetchone()[0]));counts={k:db.execute('SELECT count(*) FROM '+k).fetchone()[0] for k in ('ticks','decisions','events','cohort_plans')};sessions=db.execute('SELECT count(*) FROM sessions WHERE clean=1').fetchone()[0]
  if counts!=r['counts'] or counts['ticks']!=750001 or counts['cohort_plans']!=2 or len(state['accounts'])!=657 or len(state['cohort_index'])!=2 or sessions<8:raise ValueError('cohort persistence counts')
  for (t,payload),item in zip(db.execute('SELECT t,payload FROM decisions ORDER BY t'),items):
   d=json.loads(zlib.decompress(payload))
   if t!=item['slot_ms'] or d['on_time']!=item['on_time'] or d['finished_ms']-t!=item['ready_ms']:raise ValueError('stored decision differs from timing')
 finally:db.close()
 samples=0;last=0
 with (folder/'synthetic_dashboard.log').open() as f:
  for line in f:
   v=json.loads(line)
   if v.get('scope')!='PRELIMINARY SYNTHETIC VIEWER':raise ValueError('viewer scope mismatch')
   samples+=1;last=max(last,v.get('accounts',0))
 if samples<2 or last!=657:raise ValueError('independent synthetic viewer evidence')
 result={'status':'pass_independent_additive_load_audit_only','scope':'synthetic_only','stress_receipt_sha256':sha(p),'timings_sha256':sha(timing_path),'counts':counts,'sessions':sessions,'viewer_samples':samples,'max_viewer_accounts':last,'p99_ms':p99,'max_ms':max(durations),'tick_over_100ms':len(timing['tick_anomalies']),'limitations':['Synthetic account and journal audit only; does not certify the production loop, public feed, live health or complete acceptance.','Tick delays and guard pauses need separate interpretation.']};out=ROOT/'receipts/PARTIAL_ADDITIVE_LOAD_AUDIT.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({k:v for k,v in result.items() if k!='limitations'}),flush=True)
if __name__=='__main__':main()
