"""Extend the existing live-service guard with system-clock checks."""
import subprocess,time
import guard4b
class ClockProbe(guard4b.Probe):
 def __init__(self,*args,**kwargs):
  super().__init__(*args,**kwargs);self.offset=None;self.clock_checked=0.;self.synchronized=False
 def read(self):
  value=super().read();now=time.monotonic();offset=time.time()-now
  if self.offset is not None and abs(offset-self.offset)>.1:value['alerts'].append('system_clock_step')
  self.offset=offset
  if now>=self.clock_checked:
   try:
    p=subprocess.run(['timedatectl','show','-p','NTPSynchronized','--value'],capture_output=True,text=True,timeout=2)
    self.synchronized=p.returncode==0 and p.stdout.strip()=='yes'
   except (OSError,subprocess.TimeoutExpired):self.synchronized=False
   self.clock_checked=now+10
  if not self.synchronized:value['alerts'].append('clock_synchronization_unconfirmed')
  return value
