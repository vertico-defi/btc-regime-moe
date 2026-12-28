"""Conservative read-only retirement timing calculation; never stops a service."""
def assess(aggregate,now_ms,*,stop_timeout_ms=30000,margin_ms=5000):
 if type(now_ms) is not int or type(stop_timeout_ms) is not int or type(margin_ms) is not int or stop_timeout_ms<=0 or margin_ms<0:raise ValueError('invalid clock or stop budget')
 checkpoint=aggregate.get('checkpoint_ms');observed=aggregate.get('observed_at_ms')
 if type(checkpoint) is not int or type(observed) is not int or checkpoint>observed or observed>now_ms:raise ValueError('invalid checkpoint observation clock')
 age=now_ms-checkpoint;next_decision=(checkpoint//60000+1)*60000;remaining=next_decision-now_ms
 safe=(aggregate.get('status')=='aggregate_checkpoint_check_only' and aggregate.get('flat_no_pending') is True and now_ms-observed<=500 and age<=1000 and checkpoint%60000>=1000 and remaining>=stop_timeout_ms+margin_ms)
 return {'status':'candidate_window_only','safe_window':safe,'checkpoint_age_ms':age,'milliseconds_to_next_minute':remaining,'required_stop_budget_ms':stop_timeout_ms+margin_ms,'limitations':['A concurrent decision or service-state change can invalidate this observation immediately.','Caller must independently verify publisher, pilot, standby, source identity, service controls and rollback.','This calculation does not authorize or perform retirement.']}
