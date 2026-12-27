"""Independent read-only audit of both completed synthetic compact stores."""
import hashlib,itertools,json,os,sqlite3,sys,zlib
from pathlib import Path
from urllib.parse import quote
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
from storage_codec import unpack_market,unpack_event,unpack_decision
PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python'

def open_synthetic(path):
 path=Path(path).absolute();base=ROOT/'tmp/synthetic'
 if base not in path.parents or path.resolve()!=path or path.is_symlink() or not path.is_file():raise ValueError('unsafe audit source')
 return sqlite3.connect('file:'+quote(str(path),safe='/')+'?mode=ro',uri=True)

def verify(source,target):
 a=open_synthetic(source);b=open_synthetic(target)
 try:
  a.execute('BEGIN');b.execute('BEGIN')
  if a.execute('PRAGMA integrity_check').fetchone()[0]!='ok' or b.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('synthetic store integrity')
  source_ticks=a.execute('SELECT t,exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size FROM ticks ORDER BY t');n=0
  for first,last,count,payload in b.execute('SELECT start_t,end_t,n,payload FROM market_segments ORDER BY start_t'):
   rows=unpack_market(payload)
   if len(rows)!=count or not rows or rows[0][0]!=first or rows[-1][0]!=last:raise ValueError('segment bounds')
   for row in rows:
    if tuple(next(source_ticks,None) or ())!=row:raise ValueError('market reconstruction mismatch')
    n+=1
  if source_ticks.fetchone() is not None:raise ValueError('missing final market rows')
  original=a.execute('SELECT t,account,ordinal,payload FROM events ORDER BY t,account,ordinal');compressed=b.execute('SELECT e.t,a.identity,e.ordinal,e.payload FROM events e JOIN accounts a ON a.id=e.account_id ORDER BY e.t,a.identity,e.ordinal');events=0
  for x,y in itertools.zip_longest(original,compressed):
   if x is None or y is None or tuple(x[:3])!=tuple(y[:3]) or zlib.decompress(x[3])!=unpack_event(y[3],y[1]):raise ValueError('event reconstruction mismatch')
   events+=1
  names={i:name for i,name in b.execute('SELECT id,identity FROM models')};original=a.execute('SELECT t,payload FROM decisions ORDER BY t');compressed=b.execute('SELECT t,payload FROM decisions ORDER BY t');decisions=0
  for x,y in itertools.zip_longest(original,compressed):
   if x is None or y is None or x[0]!=y[0] or zlib.decompress(x[1])!=unpack_decision(y[1],names):raise ValueError('decision reconstruction mismatch')
   decisions+=1
  for table in ('meta','daily_marks','sessions','cohort_plans'):
   exists_a=a.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone();exists_b=b.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(table,)).fetchone()
   if bool(exists_a)!=bool(exists_b):raise ValueError('metadata table mismatch')
   if exists_a and a.execute('SELECT * FROM '+table+' ORDER BY 1').fetchall()!=b.execute('SELECT * FROM '+table+' ORDER BY 1').fetchall():raise ValueError('metadata content mismatch')
  return {'ticks':n,'events':events,'decisions':decisions}
 finally:b.close();a.close()

def main():
 if Path(sys.executable).resolve()!=PY.resolve():raise ValueError('wrong interpreter')
 read=lambda name:json.loads((ROOT/'receipts'/name).read_text());full=read('SYNTHETIC_STORAGE_BENCHMARK_V2.json');subset=read('SYNTHETIC_33_STORAGE_PROJECTION.json');source=read('PARTIAL_ADDITIVE_LOAD.json')
 if full.get('status')!='pass_synthetic_lossless_storage_benchmark_v2_only' or subset.get('status')!='pass_synthetic_33_policy_storage_projection_only' or source.get('scope')!='synthetic_only':raise ValueError('incompatible benchmark receipts')
 codec_sha=hashlib.sha256((HERE/'storage_codec.py').read_bytes()).hexdigest();source_sha=hashlib.sha256((ROOT/'receipts/PARTIAL_ADDITIVE_LOAD.json').read_bytes()).hexdigest()
 if full.get('codec_sha256')!=codec_sha or subset.get('codec_sha256')!=codec_sha or full.get('source_receipt_sha256')!=source_sha or subset.get('source_receipt_sha256')!=source_sha:raise ValueError('benchmark source or codec changed')
 full_result=verify(Path(source['fixture'])/'paper.sqlite3',Path(full['output'])/'compact.sqlite3');subset_result=verify(Path(subset['output'])/'baseline.sqlite3',Path(subset['output'])/'compact.sqlite3')
 if full_result!={'ticks':full['market_rows'],'events':full['event_rows'],'decisions':full['decisions']} or subset_result!={'ticks':subset['ticks'],'events':subset['events'],'decisions':subset['decisions']}:raise ValueError('audit count mismatch')
 result={'status':'pass_independent_synthetic_storage_audit_only','scope':'synthetic_only','full':full_result,'subset_33':subset_result,'limitations':['Checks synthetic closed stores only; production integration, live inputs and crash recovery of the compact schema remain unverified.']};p=ROOT/'receipts/INDEPENDENT_SYNTHETIC_STORAGE_AUDIT.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({k:v for k,v in result.items() if k!='limitations'},sort_keys=True),flush=True)
if __name__=='__main__':main()
