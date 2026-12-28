"""Durable synthetic staged publisher state; no wallet, chain or network."""
import fcntl,hashlib,json,os,shutil,sqlite3
from pathlib import Path
from publisher_staging_fixture import SyntheticState
from publisher_v2_codec_fixture import SIZE,decode_fixture
from storage_monitor import protected_reserve
ROOT=Path(__file__).resolve().parents[1]
def pack(state):
 s=state.staged
 return {'authority':state.authority.hex(),'sequence':state.sequence,'committed':None if state.committed is None else state.committed.hex(),'staged':None if s is None else {'sequence':s['sequence'],'digest':s['digest'].hex(),'data':bytes(s['data']).hex(),'rejection':s['rejection']},'rejections':state.rejections}
def unpack(data,authority):
 if not isinstance(data,dict) or set(data)!={'authority','sequence','committed','staged','rejections'} or data['authority']!=authority.hex() or type(data['sequence']) is not int or data['sequence']<0 or not isinstance(data['rejections'],list):raise ValueError('invalid synthetic stored state')
 state=SyntheticState(authority);state.sequence=data['sequence'];state.rejections=data['rejections'];raw=data['committed']
 for r in state.rejections:
  if not isinstance(r,dict) or set(r)!={'sequence','reason','expected_sha256','payload_sha256','payload_hex'} or type(r['sequence']) is not int or r['sequence']<=0 or r['reason'] not in ('digest_mismatch','invalid_payload','nonmonotone_source'):raise ValueError('invalid synthetic rejection history')
  rejected=bytes.fromhex(r['payload_hex'])
  if len(rejected)!=SIZE or len(bytes.fromhex(r['expected_sha256']))!=32 or hashlib.sha256(rejected).hexdigest()!=r['payload_sha256']:raise ValueError('invalid synthetic rejection fingerprint')
 if raw is not None:
  state.committed=bytes.fromhex(raw);decode_fixture(state.committed)
  if state.sequence==0:raise ValueError('committed synthetic sequence missing')
 elif state.sequence!=0:raise ValueError('synthetic committed payload missing')
 s=data['staged']
 if s is not None:
  if not isinstance(s,dict) or set(s)!={'sequence','digest','data','rejection'} or type(s['sequence']) is not int or s['sequence']<=state.sequence:raise ValueError('invalid synthetic stored stage')
  digest=bytes.fromhex(s['digest']);blob=bytes.fromhex(s['data']);reason=s['rejection']
  if len(digest)!=32 or len(blob)>SIZE or reason not in (None,'digest_mismatch','invalid_payload','nonmonotone_source') or (reason is not None and len(blob)!=SIZE):raise ValueError('invalid synthetic stage content')
  if reason=='digest_mismatch' and hashlib.sha256(blob).digest()==digest:raise ValueError('inconsistent synthetic digest rejection')
  if reason in ('invalid_payload','nonmonotone_source') and hashlib.sha256(blob).digest()!=digest:raise ValueError('inconsistent synthetic rejection digest')
  if reason=='invalid_payload':
   try:decode_fixture(blob)
   except ValueError:pass
   else:raise ValueError('synthetic payload was not invalid')
  if reason=='nonmonotone_source' and (state.committed is None or decode_fixture(blob)['source_timestamp_ms']>decode_fixture(state.committed)['source_timestamp_ms']):raise ValueError('synthetic source rejection is inconsistent')
  state.staged={'sequence':s['sequence'],'digest':digest,'data':bytearray(blob),'rejection':reason}
 return state
class SyntheticStore:
 def __init__(self,folder,authority):
  folder=Path(folder).absolute();base=ROOT/'tmp/synthetic'
  if base not in folder.parents or folder.resolve()!=folder or folder.is_symlink():raise ValueError('synthetic folder required')
  if shutil.disk_usage(ROOT).free<protected_reserve()+256*1024**2:raise ValueError('protected disk reserve')
  folder.mkdir(mode=0o700,parents=True,exist_ok=True);fd=os.open(folder/'publisher_stage.lock',os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600);self.lock=os.fdopen(fd,'a+')
  try:
   fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB);p=folder/'publisher_stage.sqlite3'
   if p.is_symlink():raise ValueError('unsafe synthetic store')
   self.db=sqlite3.connect(p);self.db.execute('PRAGMA synchronous=FULL');self.db.execute('CREATE TABLE IF NOT EXISTS state(id INTEGER PRIMARY KEY CHECK(id=1),payload BLOB NOT NULL,digest BLOB NOT NULL)');self.db.commit();row=self.db.execute('SELECT payload,digest FROM state WHERE id=1').fetchone()
   if row is None:self.state=SyntheticState(authority);self._save()
   else:
    raw,digest=row
    if hashlib.sha256(raw).digest()!=digest:raise ValueError('synthetic stored state hash mismatch')
    self.state=unpack(json.loads(raw),authority)
  except BaseException:
   if hasattr(self,'db'):self.db.close()
   self.lock.close();raise
 def _save(self):
  if shutil.disk_usage(ROOT).free<protected_reserve()+256*1024**2:raise ValueError('protected disk reserve')
  raw=json.dumps(pack(self.state),sort_keys=True,separators=(',',':'),allow_nan=False).encode();self.db.execute('INSERT OR REPLACE INTO state VALUES(1,?,?)',(raw,hashlib.sha256(raw).digest()));self.db.commit()
 def call(self,name,*args):
  if name not in ('begin','append','commit','abort_failed'):raise ValueError('unsupported synthetic action')
  before=pack(self.state)
  try:result=getattr(self.state,name)(*args)
  except BaseException:
   if pack(self.state)!=before:self._save()
   raise
  self._save();return result
 def close(self):
  try:self.db.close()
  finally:self.lock.close()
