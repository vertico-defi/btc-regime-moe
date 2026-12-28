"""Read-only parent-side post-retirement verification; no service control.

The caller must separately authenticate its transition plan and publisher
resolution. This module does not launch or stop a worker and is not yet a
production supervisor.
"""
import os,subprocess,time,types
from pathlib import Path
from production_lifecycle import RetirementEvidence
from successor_heartbeat import check as heartbeat
from successor_monitor import filter_sample
import service_identity

def external_owner(lock_path,pid,ticks,worker_cwd,worker_args):
 try:
  if type(pid) is not int or pid<=0 or type(ticks) is not int or ticks<0 or not isinstance(worker_args,(tuple,list)) or not worker_args or any(not isinstance(x,str) or not x for x in worker_args):return False
  first=service_identity.proc_identity(pid)
  if first['uid']!=os.getuid() or first['ticks']!=ticks or first['state'] not in ('R','S','D','I') or first['cwd']!=str(Path(worker_cwd)) or first['args'][-len(worker_args):]!=list(worker_args):return False
  if not service_identity.owner_is_held(lock_path,pid):return False
  second=service_identity.proc_identity(pid)
  return second['state'] in ('R','S','D','I') and all(first[k]==second[k] for k in ('pid','uid','ticks','cwd','args'))
 except (OSError,ValueError,TypeError,KeyError):return False

class ExternalRetirementEvidence(RetirementEvidence):
 """Authenticate a final receipt and a known child-held lock without acquiring it."""
 def __init__(self,unit,legacy_dir,legacy_args,lock_path,owner_pid,owner_ticks,worker_cwd,worker_args,dbpath,receipt,expected_sha,interim,source_paths,*,require_disabled,fragment=None):
  self.external_pid=owner_pid;self.external_ticks=owner_ticks
  def owner():return external_owner(lock_path,owner_pid,owner_ticks,worker_cwd,worker_args)
  def observer():return service_identity.observe_retired_external(unit,legacy_dir,legacy_args,lock_path,owner_pid,owner_ticks,worker_cwd,worker_args,require_disabled=require_disabled,fragment=fragment)
  super().__init__(types.SimpleNamespace(path=Path(lock_path),pid=owner_pid),dbpath,receipt,expected_sha,interim,source_paths,observer,owner_pid=owner_pid,lock_check=owner)

class ParentGuard:
 """Apply existing resource policy only after independently checking evidence."""
 def __init__(self,evidence,panel,pid,ticks,identity,*,standby_check=None,bootstrap_seconds=8,monotonic=time.monotonic):
  if not isinstance(evidence,ExternalRetirementEvidence) or evidence.external_pid!=pid or evidence.external_ticks!=ticks or type(bootstrap_seconds) not in (int,float) or not 0<bootstrap_seconds<=8:raise ValueError('external retirement evidence is required')
  self.evidence=evidence;self.panel=Path(panel).absolute();self.pid=pid;self.ticks=ticks;self.identity=identity;self.standby_check=standby_check;self.bootstrap_seconds=float(bootstrap_seconds);self.monotonic=monotonic;self.started=monotonic();self.seen=False
  if not evidence.slow():raise ValueError('external retirement evidence is not current')
 def observe(self,sample):
  try:
   valid=self.evidence.slow() is True;fresh=heartbeat(self.panel,self.pid,self.ticks,self.identity)
   if fresh:self.seen=True
   no_panel=not self.panel.exists() and not self.panel.is_symlink()
   standby=not no_panel and not self.panel.is_symlink() and not self.seen and self.standby_check is not None and self.standby_check(self.panel,self.pid,self.ticks) is True
   boot=valid and not self.seen and (no_panel or standby) and 0<=self.monotonic()-self.started<=self.bootstrap_seconds
   ownership={'phase':'bootstrapping' if boot else 'after_retirement','retirement_verified':valid,'ownership_verified':valid,'successor_heartbeat_fresh':bool(fresh)}
   return filter_sample(sample,ownership)
  except (OSError,ValueError,TypeError,AttributeError,RuntimeError,subprocess.SubprocessError):
   safe=dict(sample) if isinstance(sample,dict) else {};alerts=safe.get('alerts') if isinstance(safe.get('alerts'),list) else [];warnings=safe.get('warnings') if isinstance(safe.get('warnings'),list) else []
   return {**safe,'alerts':list(alerts)+['external_lifecycle_unconfirmed'],'warnings':warnings},['external_lifecycle_unconfirmed']
