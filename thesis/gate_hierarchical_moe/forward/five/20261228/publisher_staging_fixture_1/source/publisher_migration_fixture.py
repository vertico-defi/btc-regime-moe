"""Synthetic v1/v2 consumer prototype; no network, publisher or wallet access."""
import hashlib
from publisher_v2_codec_fixture import decode_versioned_fixture,ROSTER
class FixtureConsumer:
 def __init__(self):self.last={};self.histories={'legacy':[],'successor':[]}
 def ingest(self,blob,*,synthetic_fixture=False):
  if synthetic_fixture is not True:raise ValueError('synthetic fixture required')
  data=decode_versioned_fixture(blob);version=blob[0];cohort='legacy' if version==1 else 'successor' if version==2 else None
  if cohort is None:raise ValueError('unsupported cohort')
  rows=data['portfolios'];ids=[x['model_id'] for x in rows]
  if len(set(ids))!=len(ids) or (version==1 and len(ids)!=18) or (version==2 and ids!=list(ROSTER)):raise ValueError('invalid cohort roster')
  t=data['source_timestamp_ms'];digest=hashlib.sha256(blob).hexdigest();previous=self.last.get(cohort)
  if previous is not None:
   if t<previous[0] or (t==previous[0] and digest!=previous[1]):raise ValueError('nonmonotone or conflicting fixture snapshot')
   if t==previous[0]:return {'status':'synthetic_duplicate_ignored','cohort':cohort,'count':len(rows)}
  self.last[cohort]=(t,digest);self.histories[cohort].append({'timestamp_ms':t,'portfolios':rows,'version':version})
  return {'status':'synthetic_snapshot_accepted','cohort':cohort,'count':len(rows)}
