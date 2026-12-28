"""User-systemd adapter restricted to uniquely named synthetic sleep units."""
import re,subprocess,uuid
class FixtureService:
 def __init__(self):self.token=uuid.uuid4().hex;self.unit='gate-five-fixture-'+self.token+'.service';self.description='Gate five isolated fixture '+self.token;self.created=False
 def command(self,*args):
  p=subprocess.run(['systemctl','--user',*args],stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=10)
  if p.returncode:raise RuntimeError('synthetic systemctl failed: '+p.stderr[-500:])
  return p.stdout
 def create(self):
  if self.created:raise ValueError('fixture already created')
  p=subprocess.run(['systemd-run','--user','--quiet','--unit',self.unit,'--description',self.description,'--property=Restart=no','--property=Nice=15','--property=IOSchedulingClass=idle','--property=RuntimeMaxSec=120','/usr/bin/sleep','100'],stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=15)
  if p.returncode:raise RuntimeError('synthetic systemd-run failed: '+p.stderr[-500:])
  self.created=True;return self.inspect()
 def inspect(self):
  if not self.created or not re.fullmatch(r'gate-five-fixture-[0-9a-f]{32}\.service',self.unit):raise ValueError('unsafe fixture identity')
  text=self.command('show',self.unit,'-p','Description','-p','ActiveState','-p','MainPID','-p','Transient');data=dict(x.split('=',1) for x in text.splitlines() if '=' in x)
  if data.get('Description')!=self.description or data.get('Transient')!='yes':raise ValueError('synthetic unit identity mismatch')
  return data
 def restart(self):
  current=self.inspect()
  if current.get('ActiveState')!='active' or int(current.get('MainPID','0'))<=0:raise ValueError('synthetic unit not active')
  self.command('restart',self.unit);return self.inspect()
 def stop(self):
  current=self.inspect()
  if current.get('ActiveState')!='active' or int(current.get('MainPID','0'))<=0:raise ValueError('synthetic unit not active')
  self.command('stop',self.unit);self.created=False
