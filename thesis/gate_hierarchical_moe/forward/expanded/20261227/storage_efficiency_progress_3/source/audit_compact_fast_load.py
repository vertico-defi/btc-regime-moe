"""Independent read-only record and recovery audit of a synthetic compact load."""
import hashlib,json,os,sqlite3,sys
from pathlib import Path
from urllib.parse import quote
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
from compact_recovery_fixture import CompactFixture,encode
from reference_roster import REFERENCE_SOURCE
from storage_codec import unpack_market,unpack_event,unpack_decision
PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 p=ROOT/'receipts/SYNTHETIC_COMPACT_FAST_LOAD.json';r=json.loads(p.read_text());folder=Path(r['output']).absolute();base=ROOT/'tmp/synthetic'
 if r.get('status')!='pass_synthetic_compact_fast_load_only' or r.get('scope')!='synthetic_only' or base not in folder.parents or folder.resolve()!=folder:raise ValueError('invalid synthetic compact source')
 prior=json.loads((ROOT/'receipts/PARTIAL_ADDITIVE_LOAD.json').read_text());input_hashes={name:sha(ROOT/name) for name in ('MODEL_INVENTORY.json','space_budget.json')}
 if any(prior['source_sha256'].get(name)!=digest for name,digest in input_hashes.items()):raise ValueError('model inventory or protected budget differs from prior verified source')
 for name,digest in r['source_sha256'].items():
  path=(ROOT/name).absolute()
  if ROOT not in path.parents or path.resolve()!=path or sha(path)!=digest:raise ValueError('load source changed '+name)
 timing_path=folder/'timings.json'
 if sha(timing_path)!=r['timings_sha256']:raise ValueError('timing data changed')
 timing=json.loads(timing_path.read_text());pairs=timing['decisions'];durations=sorted(float(x[1]) for x in pairs);pos=(len(durations)-1)*.99;lo=int(pos);p99=durations[lo]+(durations[min(lo+1,len(durations)-1)]-durations[lo])*(pos-lo)
 if len(pairs)!=r['decision_count'] or len(pairs)<1000 or abs(p99-r['decision_p99_ms'])>1e-8 or abs(max(durations)-r['decision_max_ms'])>1e-8 or len(timing['tick_anomalies'])!=r['tick_over_100ms']:raise ValueError('synthetic timing mismatch')
 path=folder/'compact.sqlite3'
 if path.is_symlink() or not path.is_file():raise ValueError('unsafe compact database')
 db=sqlite3.connect('file:'+quote(str(path),safe='/')+'?mode=ro',uri=True);mh=hashlib.sha256();eh=hashlib.sha256();dh=hashlib.sha256();ticks=events=decisions=0
 try:
  db.execute('BEGIN')
  if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('synthetic compact database integrity')
  signature=json.loads(db.execute("SELECT v FROM meta WHERE k='signature'").fetchone()[0])
  if signature['scope']!='synthetic_compact_fixture_v1' or len(signature['roster'])!=639:raise ValueError('synthetic compact roster')
  names={i:name for i,name in db.execute('SELECT id,identity FROM models')}
  for first,last,n,payload in db.execute('SELECT start_t,end_t,n,payload FROM market_segments ORDER BY start_t'):
   rows=unpack_market(payload)
   if len(rows)!=n or rows[0][0]!=first or rows[-1][0]!=last:raise ValueError('market segment boundaries')
   for row in rows:mh.update(encode(row)+b'\n');ticks+=1
  for row in db.execute('SELECT * FROM open_ticks ORDER BY t'):mh.update(encode(tuple(row))+b'\n');ticks+=1
  for t,key,n,payload in db.execute('SELECT e.t,a.identity,e.ordinal,e.payload FROM events e JOIN accounts a ON a.id=e.account_id ORDER BY e.t,a.identity,e.ordinal'):eh.update(encode([t,key,n])+b'\n'+unpack_event(payload,key)+b'\n');events+=1
  for t,payload in db.execute('SELECT t,payload FROM decisions ORDER BY t'):
   if decisions>=len(pairs) or pairs[decisions][0]!=t:raise ValueError('timing decision clock mismatch')
   dh.update(str(t).encode()+b'\n'+unpack_decision(payload,names)+b'\n');decisions+=1
 finally:db.close()
 if (ticks,events,decisions)!=(r['slots'],r['event_count'],r['decision_count']) or mh.hexdigest()!=r['market_sha256'] or eh.hexdigest()!=r['event_sha256'] or dh.hexdigest()!=r['decision_sha256']:raise ValueError('synthetic compact record mismatch')
 roster=list(REFERENCE_SOURCE)+[x['key'] for x in json.loads((ROOT/'MODEL_INVENTORY.json').read_text())['labels']];j=CompactFixture(folder,roster)
 try:
  if hashlib.sha256(encode(j.recover())).hexdigest()!=r['final_state_sha256']:raise ValueError('independent recovered state mismatch')
 finally:j.close()
 samples=0
 with (folder/'synthetic_viewer.log').open() as f:
  for line in f:
   if json.loads(line).get('scope')!='SYNTHETIC COMPACT METADATA VIEWER':raise ValueError('invalid synthetic viewer scope')
   samples+=1
 if samples<2:raise ValueError('insufficient synthetic viewer evidence')
 if any(sha(ROOT/name)!=digest for name,digest in input_hashes.items()):raise ValueError('audit input changed during verification')
 result={'status':'pass_independent_synthetic_compact_fast_load_audit_only','scope':'synthetic_only','load_sha256':sha(p),'input_sha256':input_hashes,'ticks':ticks,'events':events,'decisions':decisions,'p99_ms':p99,'max_ms':max(durations),'tick_over_100ms':len(timing['tick_anomalies']),'viewer_samples':samples,'limitations':['One synthetic cohort only; does not certify production, dynamic admission, real-time feed or full terminal functionality.','Tick delays and live operational effects require separate review.']};out=ROOT/'receipts/INDEPENDENT_SYNTHETIC_COMPACT_FAST_LOAD_AUDIT.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({k:v for k,v in result.items() if k!='limitations'},sort_keys=True),flush=True)
if __name__=='__main__':main()
