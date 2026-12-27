"""Pure fail-closed transition checks; this module never controls a service.

This contract is an implementation aid, not production or retirement
authorization. Callers must acquire authentic live evidence separately.
"""
import math
ROSTER=('VOL','NET','FIX','GATE','REG')
MAX_AGE_SECONDS=5
def blockers(e,now):
 out=[]
 def need(condition,message):
  if condition is not True:out.append(message)
 def recent(section):
  t=section.get('observed_at')
  return type(t) in (int,float) and math.isfinite(t) and 0<=now-t<=MAX_AGE_SECONDS
 if type(now) not in (int,float) or not math.isfinite(now):raise ValueError('invalid clock')
 for name in ('pilot','publisher','legacy','standby','capacity','rollback'):
  if not isinstance(e.get(name),dict):out.append('missing '+name+' evidence')
 pilot=e.get('pilot',{});publisher=e.get('publisher',{});old=e.get('legacy',{});standby=e.get('standby',{});capacity=e.get('capacity',{});rollback=e.get('rollback',{})
 if not all(isinstance(x,dict) for x in (pilot,publisher,old,standby,capacity,rollback)):return sorted(set(out))
 need(pilot.get('independently_verified') is True,'pilot not independently verified')
 need(publisher.get('dependency_resolved') is True and recent(publisher),'publisher dependency unresolved or stale')
 need(old.get('running') is True and old.get('writer_verified') is True and recent(old),'legacy identity not fresh and verified')
 need(type(old.get('accounts')) is int and old['accounts']==18 and old.get('all_flat') is True and type(old.get('pending_actions')) is int and old['pending_actions']==0,'legacy has exposure, pending actions or wrong roster')
 need(standby.get('data_only') is True and type(standby.get('accounts')) is int and standby['accounts']==0 and type(standby.get('warmup_slots')) is int and standby['warmup_slots']>=18001 and standby.get('feed_valid') is True and recent(standby),'successor standby not ready')
 need(capacity.get('verified') is True and type(capacity.get('free_bytes')) is int and type(capacity.get('required_bytes')) is int and capacity.get('required_bytes',0)>=20*1024**3 and capacity.get('free_bytes',-1)>=capacity.get('required_bytes',0) and recent(capacity),'insufficient or stale protected capacity')
 need(rollback.get('isolated_test_passed') is True and rollback.get('service_configuration_preserved') is True,'rollback is not verified')
 need(tuple(standby.get('intended_roster',()))==ROSTER,'successor roster mismatch')
 return sorted(set(out))
