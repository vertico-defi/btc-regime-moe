"""Read-only fixture classifier for restart after standby or successor arm.

Classification is not ownership evidence or authorization. The subsequent
worker must independently verify lifecycle and obtain the journal writer lock.
"""
import hashlib,json,sqlite3,zlib
from pathlib import Path
from production_cohort_journal import expand
from production_journal import encode
ROOT=Path(__file__).resolve().parents[1];ROSTER=('VOL','NET','FIX','GATE','REG')

def classify(state,last):
 if state is None:
  if last is not None:raise ValueError('uncommitted fixture ticks without checkpoint')
  return 'standby_candidate'
 if not isinstance(state,dict) or set(state)!={'timestamp_ms','missed','decisions','faulted','pending','cohorts'} or state['timestamp_ms']!=last or type(last) is not int or last<0 or last%100 or type(state['faulted']) is not bool or state['faulted'] or any(type(state[k]) is not int or state[k]<0 for k in ('missed','decisions')) or not isinstance(state['pending'],dict) or not isinstance(state['cohorts'],dict):raise ValueError('invalid fixture checkpoint')
 pending=state['pending'];cohorts=state['cohorts']
 if not pending and not cohorts and state['decisions']==0:return 'standby_candidate'
 if pending=={'five':list(ROSTER)} and not cohorts:return 'successor_pending_recovery'
 if not pending and set(cohorts)=={'five'}:
  c=cohorts['five']
  if isinstance(c,dict) and set(c)=={'roster','t0','accounts'} and isinstance(c['roster'],(list,tuple)) and tuple(c['roster'])==ROSTER and type(c['t0']) is int and c['t0']>=0 and c['t0']%60000==0 and c['t0']<=last and isinstance(c['accounts'],dict) and set(c['accounts'])==set(ROSTER):return 'successor_active_recovery'
 raise ValueError('ambiguous or incompatible fixture cohort state')

def inspect(folder,signature):
 folder=Path(folder).absolute();fixture=folder.parent.parent;base=ROOT/'tmp/synthetic'
 if fixture.parent!=base or folder.parent!=fixture/'production' or folder.resolve()!=folder or folder.is_symlink() or fixture.is_symlink():raise ValueError('only isolated synthetic recovery is currently verified')
 if not isinstance(signature,dict) or signature.get('schema')!='five_production_v1' or tuple(signature.get('roster',()))!=ROSTER:raise ValueError('fixture signature or roster differs')
 marker=folder.parent/'generation.json';dbpath=folder/'paper.sqlite3'
 if marker.is_symlink() or dbpath.is_symlink() or not marker.is_file() or not dbpath.is_file():raise ValueError('fixture generation or journal missing')
 expected={'folder':folder.name,'signature_sha256':hashlib.sha256(encode(signature)).hexdigest()}
 if json.loads(marker.read_text())!=expected:raise ValueError('fixture generation mismatch')
 db=sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True,timeout=5)
 try:
  db.execute('PRAGMA query_only=ON');db.execute('BEGIN');meta=dict(db.execute("SELECT k,v FROM meta WHERE k IN ('signature','checkpoint')"));last=db.execute('SELECT max(t) FROM ticks').fetchone()[0]
  if meta.get('signature')!=encode({'scope':'production','signature':signature}):raise ValueError('fixture journal signature mismatch')
  raw=meta.get('checkpoint');state=None if raw is None else expand(json.loads(zlib.decompress(raw)));status=classify(state,last)
 finally:db.close()
 return {'status':status,'checkpoint_ms':last,'limitations':['Read-only classification is not writer ownership or transition authorization.','The worker must reacquire exclusive journal ownership and verify the lifecycle.']}
