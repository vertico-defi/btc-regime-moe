"""Metadata-only helpers for a future public-feed client; never starts a feed."""
import math
def safe_reason(value):
 if value is None:return None
 value=str(value)
 if len(value)>160 or any(ord(c)<32 or ord(c)>126 for c in value):return '[omitted: non-printable or long reason]'
 lower=value.lower()
 if any(x in lower for x in ('token','secret','password','authorization','api_key','https://','wss://')):return '[omitted: sensitive-looking reason]'
 return value
def exception_metadata(exc,phase):
 received=getattr(exc,'rcvd',None);sent=getattr(exc,'sent',None);cause=exc.__cause__ or exc.__context__
 def close(x):
  if x is None:return None
  code=getattr(x,'code',None);return {'code':int(code) if isinstance(code,int) else None,'reason':safe_reason(getattr(x,'reason',None))}
 return {'phase':phase,'error_type':type(exc).__name__,'received_close':close(received),'sent_close':close(sent),'underlying_error_type':type(cause).__name__ if cause else None,'underlying_errno':getattr(cause,'errno',None) if cause else None}
def timing(now,last_valid,last_message,scheduled,latency):
 def elapsed(t):return None if t is None else round(max(0.,now-t),3)
 return {'seconds_since_last_valid':elapsed(last_valid),'seconds_since_last_message':elapsed(last_message),'event_loop_delay_ms':round(max(0.,now-scheduled)*1000,3),'websocket_reported_ping_latency_ms':round(latency*1000,3) if type(latency) in (float,int) and math.isfinite(latency) and latency>=0 else None}
