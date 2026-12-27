"""Preparation-only pause gate; a live worker is never paused by this gate."""
class PrepGate:
 def __init__(self):self.healthy=0;self.paused=False;self.live=False
 def update(self,alerts,ready):
  if self.live:return []
  if not isinstance(alerts,list):alerts=['invalid_guard_sample']
  actions=[]
  if alerts:
   self.healthy=0
   if not self.paused:self.paused=True;actions.append('pause')
  else:
   self.healthy+=1
   if self.paused and self.healthy>=3:self.paused=False;actions.append('resume')
  if bool(ready) and not self.paused and self.healthy>=3:self.live=True;actions.append('go')
  return actions
