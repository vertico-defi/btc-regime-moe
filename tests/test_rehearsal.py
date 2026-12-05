import sys,tempfile
from pathlib import Path
sys.path.insert(0,'src')
import rehearsal

class Clock:
 def __init__(self,n):self.wall=n;self.mono=n
 def time_ns(self):return self.wall
 def monotonic_ns(self):return self.mono

def test_scheduler_restart_and_skew():
 oldtime,oldmono=rehearsal.time.time_ns,rehearsal.time.monotonic_ns;step=rehearsal.STEP;clock=Clock(1_800_000_000_000_000_000//step*step);rehearsal.time.time_ns=clock.time_ns;rehearsal.time.monotonic_ns=clock.monotonic_ns
 try:
  with tempfile.TemporaryDirectory() as td:
   path=Path(td)/'rehearsal.sqlite';r=rehearsal.Runner(path);r.connected={'gate':True,'okx':True};snap={'seqId':1,'prevSeqId':-1,'ts':str((clock.wall//1_000_000)-100),'bids':[[str(100-i*.1),'1'] for i in range(20)],'asks':[[str(101+i*.1),'2'] for i in range(20)]};r.ok.apply('snapshot',snap,clock.wall-1)
   for _ in range(342):
    t=r.next;clock.wall=t+100_000_000;clock.mono=t+100_000_000;r.gate={'bids':snap['bids'],'asks':snap['asks'],'exchange_ms':t//1_000_000-100,'received_ns':t-100_000_000};r.ok.timestamp_ms=t//1_000_000-100;r.ok.received_ns=t-100_000_000;r.advance(clock.wall)
   n=r.db.execute('select count(*) from predictions where confirmed_ns is not null').fetchone()[0];o=r.db.execute('select count(*) from outcomes').fetchone()[0];assert n>=2 and o>=1
   r.db.close();r.engine.ledger.close();r.lock.close();r2=rehearsal.Runner(path);assert r2.db.execute('select count(*) from predictions').fetchone()[0]==n;assert r2.db.execute('select count(*) from outcomes').fetchone()[0]==o;assert not all(r2.connected.values())
   # A wall-clock jump invalidates both feeds and cannot cause a backdated forecast.
   clock.wall+=5_000_000_000;r2.advance(clock.wall);assert not any(r2.connected.values());assert r2.db.execute('select count(*) from predictions').fetchone()[0]==n
   # Scheduler waking over two seconds late must record a skip, not a forecast.
   t=r2.next; clock.wall=t+3_000_000_000;clock.mono+=clock.wall-r2.clock_wall;r2.advance(clock.wall);assert r2.db.execute('select status from decisions where decision_ns=?',(t,)).fetchone()[0]=='skipped';assert r2.db.execute('select count(*) from predictions').fetchone()[0]==n;r2.db.close();r2.engine.ledger.close()
 finally:rehearsal.time.time_ns=oldtime;rehearsal.time.monotonic_ns=oldmono
if __name__=='__main__':test_scheduler_restart_and_skew();print('synthetic scheduler, horizon matching, restart preservation and clock jump passed')

def test_delayed_commit():
 oldtime,oldmono=rehearsal.time.time_ns,rehearsal.time.monotonic_ns;step=rehearsal.STEP;clock=Clock(1_800_000_000_000_000_000//step*step);rehearsal.time.time_ns=clock.time_ns;rehearsal.time.monotonic_ns=clock.monotonic_ns
 class DelayDB:
  def __init__(self,db,t):self.db=db;self.t=t;self.armed=False
  def execute(self,sql,*args):
   if sql.startswith('insert or ignore into predictions'):self.armed=True
   return self.db.execute(sql,*args)
  def commit(self):
   self.db.commit()
   if self.armed:self.armed=False;clock.wall=self.t+61_000_000_000
 try:
  with tempfile.TemporaryDirectory() as td:
   r=rehearsal.Runner(Path(td)/'rehearsal.sqlite');r.connected={'gate':True,'okx':True};snap={'seqId':1,'prevSeqId':-1,'ts':str(clock.wall//1_000_000-100),'bids':[[str(100-i*.1),'1'] for i in range(20)],'asks':[[str(101+i*.1),'2'] for i in range(20)]};r.ok.apply('snapshot',snap,clock.wall-1)
   for _ in range(338):
    t=r.next;clock.wall=t+100_000_000;clock.mono=t+100_000_000;r.gate={'bids':snap['bids'],'asks':snap['asks'],'exchange_ms':t//1_000_000-100,'received_ns':t-100_000_000};r.ok.timestamp_ms=t//1_000_000-100;r.ok.received_ns=t-100_000_000;r.advance(clock.wall)
   t=r.next;clock.wall=t+100_000_000;clock.mono=t+100_000_000;r.gate={'bids':snap['bids'],'asks':snap['asks'],'exchange_ms':t//1_000_000-100,'received_ns':t-100_000_000};r.ok.timestamp_ms=t//1_000_000-100;r.ok.received_ns=t-100_000_000;r.db=DelayDB(r.db,t);r.advance(clock.wall);assert r.db.db.execute('select confirmed_ns from predictions where decision_ns=?',(t,)).fetchone()[0] is None;assert r.db.db.execute('select status from decisions where decision_ns=?',(t,)).fetchone()[0]=='skipped';r.db.db.close();r.engine.ledger.close()
 finally:rehearsal.time.time_ns=oldtime;rehearsal.time.monotonic_ns=oldmono

def test_expired_pending_marked_unobservable():
 oldtime,oldmono=rehearsal.time.time_ns,rehearsal.time.monotonic_ns;step=rehearsal.STEP;clock=Clock(1_800_000_000_000_000_000//step*step);rehearsal.time.time_ns=clock.time_ns;rehearsal.time.monotonic_ns=clock.monotonic_ns
 try:
  with tempfile.TemporaryDirectory() as td:
   path=Path(td)/'rehearsal.sqlite';r=rehearsal.Runner(path);decision=clock.wall;r.db.execute('insert into predictions values (?,?,?,?)',(decision,decision+1,decision+2,'{}'));r.db.commit();r.db.close();r.engine.ledger.close();r.lock.close();clock.wall+=3*step;clock.mono+=3*step;r=rehearsal.Runner(path)
   assert r.db.execute('select count(*) from predictions where decision_ns=?',(decision,)).fetchone()[0]==1
   reason=r.db.execute('select reason from unobservable where decision_ns=?',(decision,)).fetchone()[0];assert 'horizon passed' in reason
   assert r.db.execute('select count(*) from outcomes where decision_ns=?',(decision,)).fetchone()[0]==0;r.db.close();r.engine.ledger.close();r.lock.close()
 finally:rehearsal.time.time_ns=oldtime;rehearsal.time.monotonic_ns=oldmono
