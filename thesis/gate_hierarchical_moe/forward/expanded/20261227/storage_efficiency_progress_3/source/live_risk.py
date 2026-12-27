"""Fail-closed live admission state; never pauses or signals any process."""
import math

class LiveRisk:
 def __init__(self,sustained_seconds=10):
  if type(sustained_seconds) not in (int,float) or not math.isfinite(sustained_seconds) or sustained_seconds<=0:raise ValueError('invalid sustained pressure interval')
  self.sustained_seconds=float(sustained_seconds);self.healthy=0;self.first_unhealthy=None;self.draining=False;self.previous_counters=None;self.alerts=['initializing'];self.last_time=None

 def update(self,now,sample,counters):
  """Consume operational metadata only. Drain is sticky until operator review."""
  if (type(now) not in (int,float) or not math.isfinite(now) or (self.last_time is not None and now<self.last_time)
      or not isinstance(sample,dict) or not isinstance(sample.get('alerts'),list) or not isinstance(sample.get('warnings'),list)
      or not isinstance(counters,(tuple,list)) or len(counters)!=2 or any(type(v) is not int or v<0 for v in counters)):
   self.healthy=0;self.draining=True;self.alerts=['invalid_operational_telemetry'];raise ValueError('invalid operational telemetry')
  self.last_time=now;alerts=list(sample['alerts'])+['telemetry_gap_'+str(v) for v in sample['warnings']]
  if self.previous_counters is not None and tuple(counters)!=self.previous_counters:alerts.append('legacy_operational_counter_changed')
  self.previous_counters=tuple(counters);self.alerts=alerts
  if alerts:
   self.healthy=0
   if self.first_unhealthy is None:self.first_unhealthy=now
   if now-self.first_unhealthy>=self.sustained_seconds:self.draining=True
  else:
   self.first_unhealthy=None;self.healthy=min(3,self.healthy+1)
  return {'allow_new':not self.draining and self.healthy>=3 and not alerts,'draining':self.draining,'alerts':list(alerts),'healthy_samples':self.healthy}
