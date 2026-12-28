"""Synthetic v2 staged-commit model; no chain, wallets or transactions."""
import hashlib
from publisher_v2_codec_fixture import SIZE,decode_fixture
class SyntheticState:
 def __init__(self,authority):
  if type(authority) is not bytes or len(authority)!=32:raise ValueError('synthetic authority bytes required')
  self.authority=authority;self.sequence=0;self.committed=None;self.staged=None
 def begin(self,authority,sequence,digest):
  if authority!=self.authority or type(sequence) is not int or sequence<=self.sequence or type(digest) is not bytes or len(digest)!=32 or self.staged is not None:raise ValueError('invalid synthetic stage')
  self.staged={'sequence':sequence,'digest':digest,'data':bytearray()}
 def append(self,authority,sequence,offset,chunk):
  s=self.staged
  if authority!=self.authority or s is None or sequence!=s['sequence'] or type(offset) is not int or offset!=len(s['data']) or type(chunk) is not bytes or not chunk or offset+len(chunk)>SIZE:raise ValueError('invalid synthetic chunk')
  s['data'].extend(chunk)
 def commit(self,authority,sequence):
  s=self.staged
  if authority!=self.authority or s is None or sequence!=s['sequence'] or len(s['data'])!=SIZE:raise ValueError('incomplete synthetic stage')
  blob=bytes(s['data'])
  if hashlib.sha256(blob).digest()!=s['digest']:raise ValueError('synthetic digest mismatch')
  decoded=decode_fixture(blob)
  if self.committed is not None and decoded['source_timestamp_ms']<=decode_fixture(self.committed)['source_timestamp_ms']:raise ValueError('nonmonotone synthetic source time')
  self.committed=blob;self.sequence=sequence;self.staged=None
  return {'status':'synthetic_commit_only','sequence':self.sequence,'portfolio_count':len(decoded['portfolios'])}
