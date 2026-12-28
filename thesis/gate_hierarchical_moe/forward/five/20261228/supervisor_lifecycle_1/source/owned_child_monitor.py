"""Fail-closed monitoring of an already-owned child; never controls legacy.

This is a candidate building block, not a launcher, handover controller or
authorization. A caller must authenticate all transition and publisher evidence.
"""
import math,os,subprocess,time
from supervisor_lifecycle import ParentGuard
from supervisor_transition_guard import SupervisorTransitionGuard

class OwnedChildMonitor:
 def __init__(self,child,ticks,identity,policy,*,monotonic=time.monotonic):
  if not isinstance(child,subprocess.Popen) or type(ticks) is not int or ticks<0 or not callable(identity) or not isinstance(policy,SupervisorTransitionGuard) or policy.pid!=child.pid or policy.ticks!=ticks:raise ValueError('invalid supervised child')
  self.child=child;self.ticks=ticks;self.identity=identity;self.policy=policy;self.monotonic=monotonic;self.unhealthy_since=None;self.last_time=None;self.sent=False;self.parent=None
  if not self.owned():raise ValueError('child identity or parent is unconfirmed')
 def owned(self):
  try:
   info=self.identity(self.child.pid)
   return self.child.poll() is None and isinstance(info,dict) and info.get('pid')==self.child.pid and info.get('ticks')==self.ticks and info.get('parent')==os.getpid() and info.get('state') in ('R','S','D','I')
  except (OSError,ValueError,TypeError,AttributeError):return False
 def tick(self,sample,*,parent=None):
  now=self.monotonic()
  if type(now) not in (int,float) or not math.isfinite(now) or (self.last_time is not None and now<self.last_time):raise ValueError('invalid supervisor clock')
  self.last_time=now
  if self.child.poll() is not None:return {'status':'child_exit_requires_review','allow_new':False,'signal_sent':self.sent}
  if not self.owned():return {'status':'child_identity_requires_review','allow_new':False,'signal_sent':self.sent}
  if self.sent:return {'status':'child_drain_pending','allow_new':False,'signal_sent':True}
  if parent is None and self.parent is None:result=self.policy.before_retirement(sample)
  elif parent is None:result={'status':'guard_unhealthy','allow_new':False,'alerts':['lifecycle_phase_reversal']}
  elif isinstance(parent,ParentGuard):
   if self.parent is None:self.parent=parent
   result=self.policy.after_retirement(sample,parent) if parent is self.parent else {'status':'guard_unhealthy','allow_new':False,'alerts':['lifecycle_identity_changed']}
  else:raise ValueError('authenticated parent lifecycle is required')
  if result['status']=='guard_unhealthy':
   if self.unhealthy_since is None:self.unhealthy_since=now
   if not self.sent and now-self.unhealthy_since>=10:
    if not self.owned():return {'status':'child_identity_requires_review','allow_new':False,'signal_sent':False}
    try:self.child.terminate()
    except ProcessLookupError:return {'status':'child_exit_requires_review','allow_new':False,'signal_sent':False}
    self.sent=True
    return {'status':'child_graceful_drain_requested','allow_new':False,'signal_sent':True}
  else:self.unhealthy_since=None
  return {**result,'signal_sent':self.sent}
