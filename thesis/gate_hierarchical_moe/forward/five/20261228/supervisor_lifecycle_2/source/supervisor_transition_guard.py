"""Fail-closed parent guard policy; it never controls services or a worker.

This policy is not yet a production supervisor or transition authorization.
The caller must separately authenticate publisher resolution and the handover.
"""
import subprocess
from supervisor_lifecycle import ParentGuard

class SupervisorTransitionGuard:
 def __init__(self,pid,ticks,identity,original_observer):
  if type(pid) is not int or pid<=0 or type(ticks) is not int or ticks<0 or not callable(identity) or not callable(original_observer):raise ValueError('invalid supervised identity')
  self.pid=pid;self.ticks=ticks;self.identity=identity;self.original_observer=original_observer
 def child_ok(self):
  try:
   info=self.identity(self.pid)
   return isinstance(info,dict) and info.get('pid')==self.pid and info.get('ticks')==self.ticks and info.get('state') in ('R','S','D','I')
  except (OSError,ValueError,TypeError,AttributeError):return False
 def before_retirement(self,sample):
  try:
   if not isinstance(sample,dict) or not isinstance(sample.get('alerts'),list) or not isinstance(sample.get('warnings'),list):raise ValueError('invalid resource telemetry')
   original=self.original_observer()
   if not self.child_ok() or original.get('status')!='active_writer_identity_and_lock_verified_only' or sample.get('service_state')!='active' or sample.get('monitor_count')!=1 or sample.get('service_main_pid')!=original.get('pid') or sample['alerts'] or sample['warnings']:raise ValueError('standby guard or original writer is unconfirmed')
   return {'status':'standby_guard_healthy_only','allow_new':False,'alerts':[]}
  except (OSError,ValueError,TypeError,KeyError,AttributeError,RuntimeError,subprocess.SubprocessError):
   alerts=sample.get('alerts',[]) if isinstance(sample,dict) and isinstance(sample.get('alerts'),list) else []
   warnings=sample.get('warnings',[]) if isinstance(sample,dict) and isinstance(sample.get('warnings'),list) else []
   return {'status':'guard_unhealthy','allow_new':False,'alerts':list(alerts)+['telemetry_gap_'+str(x) for x in warnings]+['standby_or_original_unconfirmed']}
 def after_retirement(self,sample,parent):
  if not self.child_ok() or not isinstance(parent,ParentGuard) or parent.pid!=self.pid or parent.ticks!=self.ticks:return {'status':'guard_unhealthy','allow_new':False,'alerts':['successor_identity_unconfirmed']}
  try:
   filtered,fatal=parent.observe(sample);alerts=list(filtered['alerts']);warnings=list(filtered['warnings'])
   if fatal or warnings or any(a!='successor_bootstrap_pending' for a in alerts):return {'status':'guard_unhealthy','allow_new':False,'alerts':alerts+['telemetry_gap_'+str(x) for x in warnings]}
   if alerts==['successor_bootstrap_pending']:return {'status':'bootstrap_wait_only','allow_new':False,'alerts':alerts}
   if alerts:return {'status':'guard_unhealthy','allow_new':False,'alerts':alerts}
   # Guard health alone never authorizes admissions or a publisher transition.
   return {'status':'active_guard_healthy_only','allow_new':False,'alerts':[]}
  except (OSError,ValueError,TypeError,KeyError,RuntimeError):return {'status':'guard_unhealthy','allow_new':False,'alerts':['external_lifecycle_unconfirmed']}
