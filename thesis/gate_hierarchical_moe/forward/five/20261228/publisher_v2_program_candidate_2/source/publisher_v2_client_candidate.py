"""Offline v2 state parser and instruction preparation; never signs or sends."""
import hashlib,os,stat,struct
from pathlib import Path
import publisher_v2_codec_fixture as codec
ROOT=Path(__file__).resolve().parents[1]
HEADER=136;SIZE=372;ACCOUNT_SIZE=HEADER+2*SIZE;MAGIC=b'VRSNAP02'
def wire(blob):
 d=codec.decode_fixture(blob)
 if any(r['max_drawdown'] is None or r['max_drawdown']<0 for r in d['portfolios']):raise ValueError('invalid drawdown')
 return d
def parse(raw,authority):
 if type(raw) is not bytes or len(raw)!=ACCOUNT_SIZE or type(authority) is not bytes or len(authority)!=32 or raw[:8]!=MAGIC or raw[8:40]!=authority or raw[129:HEADER]!=bytes(7):raise ValueError('invalid candidate v2 account')
 committed=struct.unpack_from('<Q',raw,40)[0];committed_hash=raw[48:80];stage=struct.unpack_from('<Q',raw,80)[0];stage_hash=raw[88:120];length,committed_len=struct.unpack_from('<II',raw,120);reason=raw[128]
 if committed==0:
  if committed_len!=0 or committed_hash!=bytes(32):raise ValueError('invalid empty committed state')
  current=None
 else:
  current=raw[HEADER:HEADER+SIZE]
  if committed_len!=SIZE or hashlib.sha256(current).digest()!=committed_hash:raise ValueError('invalid committed digest or length')
  wire(current)
 if length>SIZE or reason not in (0,1,2,3):raise ValueError('invalid stage metadata')
 if stage==0:
  if length!=0 or reason!=0 or stage_hash!=bytes(32):raise ValueError('invalid empty stage')
 else:
  if stage<=committed or (reason and length!=SIZE):raise ValueError('invalid stage sequence or rejection')
  data=raw[HEADER+SIZE:HEADER+SIZE+length]
  if reason==1 and hashlib.sha256(data).digest()==stage_hash:raise ValueError('inconsistent digest rejection')
  if reason in (2,3):
   if hashlib.sha256(data).digest()!=stage_hash:raise ValueError('inconsistent rejected digest')
   try:decoded=wire(data)
   except ValueError:
    if reason!=2:raise
   else:
    if reason==2 or current is None or decoded['source_timestamp_ms']>wire(current)['source_timestamp_ms']:raise ValueError('inconsistent stage rejection')
 return {'committed_sequence':committed,'committed':current,'staged_sequence':stage,'staged_hash':stage_hash,'staged_length':length,'staged_data':raw[HEADER+SIZE:HEADER+SIZE+length] if stage else b'','rejection_code':reason}
def prepare(snapshot,state,*,chunk_size=256):
 if type(snapshot) is not bytes or type(chunk_size) is not int or not 1<=chunk_size<=SIZE:raise ValueError('invalid candidate payload or chunk size')
 decoded=wire(snapshot);current=state['committed']
 if current is not None and decoded['source_timestamp_ms']<=wire(current)['source_timestamp_ms']:raise ValueError('source timestamp does not advance')
 if state['rejection_code']!=0:raise ValueError('rejected stage requires explicit recovery')
 digest=hashlib.sha256(snapshot).digest();stage=state['staged_sequence'];instructions=[]
 if stage:
  if state['staged_hash']!=digest or state['staged_data']!=snapshot[:state['staged_length']]:raise ValueError('existing stage conflicts with payload')
  sequence=stage;offset=state['staged_length']
 else:
  sequence=state['committed_sequence']+1
  if sequence>=2**64:raise ValueError('sequence exhausted')
  instructions.append(bytes([1])+struct.pack('<Q',sequence)+digest);offset=0
 while offset<SIZE:
  part=snapshot[offset:offset+chunk_size];instructions.append(bytes([2])+struct.pack('<QI',sequence,offset)+part);offset+=len(part)
 instructions.append(bytes([3])+struct.pack('<Q',sequence))
 return {'sequence':sequence,'payload_sha256':digest.hex(),'instructions':instructions,'scope':'offline_unsigned_only'}
def prepare_abort(state,*,authorized,archive_path):
 p=Path(archive_path).absolute();base=ROOT/'tmp/synthetic'
 if authorized is not True or state['rejection_code'] not in (1,2,3) or state['staged_sequence']==0 or base not in p.parents or p.resolve()!=p or p.is_symlink():raise ValueError('authorized synthetic rejected-stage archive required')
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 with os.fdopen(fd,'rb') as f:
  st=os.fstat(f.fileno())
  if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_mode&0o077 or st.st_nlink!=1:raise ValueError('unsafe synthetic stage archive')
  data=f.read(SIZE+1)
  if data!=state['staged_data'] or len(data)!=SIZE:raise ValueError('synthetic stage archive does not match')
  os.fsync(f.fileno())
 parent=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
 try:os.fsync(parent)
 finally:os.close(parent)
 return bytes([4])+struct.pack('<Q',state['staged_sequence'])
