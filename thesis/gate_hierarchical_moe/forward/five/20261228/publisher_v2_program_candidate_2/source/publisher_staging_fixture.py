"""Synthetic v2 staged-commit model; no chain, wallets or transactions."""
import hashlib
from publisher_v2_codec_fixture import SIZE,decode_fixture
class SyntheticState:
 def __init__(self,authority):
  if type(authority) is not bytes or len(authority)!=32:raise ValueError('synthetic authority bytes required')
  self.authority=authority;self.sequence=0;self.committed=None;self.staged=None;self.rejections=[]
 def begin(self,authority,sequence,digest):
  if authority!=self.authority or type(sequence) is not int or sequence<=self.sequence or type(digest) is not bytes or len(digest)!=32 or self.staged is not None:raise ValueError('invalid synthetic stage')
  self.staged={'sequence':sequence,'digest':digest,'data':bytearray(),'rejection':None}
 def append(self,authority,sequence,offset,chunk):
  s=self.staged
  if authority!=self.authority or s is None or s['rejection'] is not None or sequence!=s['sequence'] or type(offset) is not int or offset!=len(s['data']) or type(chunk) is not bytes or not chunk or offset+len(chunk)>SIZE:raise ValueError('invalid synthetic chunk')
  s['data'].extend(chunk)
 def commit(self,authority,sequence):
  s=self.staged
  if authority!=self.authority or s is None or s['rejection'] is not None or sequence!=s['sequence'] or len(s['data'])!=SIZE:raise ValueError('incomplete or rejected synthetic stage')
  blob=bytes(s['data'])
  if hashlib.sha256(blob).digest()!=s['digest']:s['rejection']='digest_mismatch';raise ValueError('synthetic digest mismatch')
  try:decoded=decode_fixture(blob)
  except ValueError:s['rejection']='invalid_payload';raise
  if self.committed is not None and decoded['source_timestamp_ms']<=decode_fixture(self.committed)['source_timestamp_ms']:s['rejection']='nonmonotone_source';raise ValueError('nonmonotone synthetic source time')
  self.committed=blob;self.sequence=sequence;self.staged=None
  return {'status':'synthetic_commit_only','sequence':self.sequence,'portfolio_count':len(decoded['portfolios'])}
 def abort_failed(self,authority,sequence):
  s=self.staged
  if authority!=self.authority or s is None or sequence!=s['sequence'] or s['rejection'] not in ('digest_mismatch','invalid_payload','nonmonotone_source'):raise ValueError('authorized rejected synthetic stage required')
  reason=s['rejection'];self.rejections.append({'sequence':sequence,'reason':reason,'expected_sha256':s['digest'].hex(),'payload_sha256':hashlib.sha256(s['data']).hexdigest(),'payload_hex':bytes(s['data']).hex()});self.staged=None;return {'status':'synthetic_rejected_stage_aborted','sequence':sequence,'reason':reason}
