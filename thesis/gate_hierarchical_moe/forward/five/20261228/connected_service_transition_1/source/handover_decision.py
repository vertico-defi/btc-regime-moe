"""Pure fail-closed handover decision rules; performs no service actions.

Every fact must come from a separately authenticated, fresh live check.
Durable intent writes and OS actions belong to a future verified controller.
"""
STATES={'waiting','stop_intent','retired','enroll_intent','active','rollback_required','successor_recovery'}
FACTS={'pilot_verified','publisher_resolved','standby_ready','safe_window','rollback_tested','source_verified','capacity_ok','legacy_active','legacy_inactive','final_checked','final_verified','successor_enrolled','successor_absent'}
def decide(state,facts):
 if state not in STATES or not isinstance(facts,dict) or set(facts)!=FACTS or any(type(v) is not bool for v in facts.values()):raise ValueError('invalid handover facts')
 f=facts
 if f['final_verified'] and not f['final_checked']:raise ValueError('final verification cannot precede checking')
 if f['legacy_active']==f['legacy_inactive'] or f['successor_enrolled']==f['successor_absent']:return {'state':state,'action':'wait_for_unambiguous_identity'}
 if state=='waiting':
  if f['successor_enrolled']:return {'state':'successor_recovery','action':'protect_successor_never_start_legacy'}
  required=('pilot_verified','publisher_resolved','standby_ready','safe_window','rollback_tested','source_verified','capacity_ok','legacy_active','successor_absent')
  return {'state':'stop_intent','action':'persist_stop_intent'} if all(f[k] for k in required) else {'state':state,'action':'wait'}
 if state=='stop_intent':
  if f['successor_enrolled']:return {'state':'successor_recovery','action':'protect_successor_never_start_legacy'}
  if f['legacy_inactive']:
   if not f['final_checked']:return {'state':state,'action':'verify_final_checkpoint'}
   return {'state':'retired','action':'final_checkpoint_verified'} if f['final_verified'] else {'state':'rollback_required','action':'rollback_only_if_successor_absent'}
  required=('pilot_verified','publisher_resolved','standby_ready','safe_window','rollback_tested','source_verified','capacity_ok','successor_absent')
  return {'state':state,'action':'request_graceful_stop'} if all(f[k] for k in required) else {'state':'waiting','action':'cancel_stale_stop_intent'}
 if state=='retired':
  if f['successor_enrolled']:return {'state':'successor_recovery','action':'protect_successor_never_start_legacy'}
  required=('legacy_inactive','final_verified','pilot_verified','publisher_resolved','standby_ready','source_verified','capacity_ok','successor_absent')
  return {'state':'enroll_intent','action':'persist_enroll_intent'} if all(f[k] for k in required) else {'state':'rollback_required','action':'rollback_only_if_successor_absent'}
 if state=='enroll_intent':
  if f['successor_enrolled']:return {'state':'active','action':'verify_successor'}
  required=('legacy_inactive','final_verified','pilot_verified','publisher_resolved','standby_ready','source_verified','capacity_ok','successor_absent')
  return {'state':state,'action':'request_single_successor_enrollment'} if all(f[k] for k in required) else {'state':'rollback_required','action':'rollback_only_if_successor_absent'}
 if state=='active':return {'state':'active','action':'monitor_successor'} if f['successor_enrolled'] and f['legacy_inactive'] else {'state':'successor_recovery','action':'protect_successor_never_start_legacy'}
 if state=='rollback_required':return {'state':'successor_recovery','action':'protect_successor_never_start_legacy'} if f['successor_enrolled'] else {'state':state,'action':'rollback_only_if_successor_absent'}
 return {'state':'successor_recovery','action':'protect_successor_never_start_legacy'}
