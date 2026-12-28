"""Verify only an owned synthetic child can be signaled by the monitor."""
import subprocess,sys,time,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
import guard4b
from owned_child_monitor import OwnedChildMonitor
from supervisor_transition_guard import SupervisorTransitionGuard

class Tests(unittest.TestCase):
 def setUp(self):
  self.child=subprocess.Popen([sys.executable,'-I','-B','-c','import time;time.sleep(60)'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
  self.ticks=guard4b.identity(self.child.pid)['ticks'];self.clock=[0.];self.sample={'service_state':'active','service_main_pid':17,'monitor_count':1,'alerts':[],'warnings':[]}
 def tearDown(self):
  if self.child.poll() is None:self.child.terminate();self.child.wait(timeout=5)
 def test_original_failure_waits_for_sustained_guard_before_child_drain(self):
  policy=SupervisorTransitionGuard(self.child.pid,self.ticks,guard4b.identity,lambda:{'status':'active_writer_identity_and_lock_verified_only','pid':17});monitor=OwnedChildMonitor(self.child,self.ticks,guard4b.identity,policy,monotonic=lambda:self.clock[0])
  self.assertEqual(monitor.tick(self.sample)['status'],'standby_guard_healthy_only');bad={**self.sample,'service_state':'inactive'}
  self.assertEqual(monitor.tick(bad)['status'],'guard_unhealthy');self.clock[0]=9.9;self.assertFalse(monitor.tick(bad)['signal_sent']);self.assertIsNone(self.child.poll())
  self.clock[0]=10.;self.assertEqual(monitor.tick(bad)['status'],'child_graceful_drain_requested');self.child.wait(timeout=5)
 def test_identity_change_never_signals_an_unconfirmed_process(self):
  changed=[False]
  def identity(pid):
   data=guard4b.identity(pid)
   if data and changed[0]:data['ticks']+=1
   return data
  policy=SupervisorTransitionGuard(self.child.pid,self.ticks,identity,lambda:{'status':'active_writer_identity_and_lock_verified_only','pid':17});monitor=OwnedChildMonitor(self.child,self.ticks,identity,policy,monotonic=lambda:self.clock[0]);changed[0]=True
  result=monitor.tick(self.sample);self.assertEqual(result['status'],'child_identity_requires_review');self.assertFalse(result['signal_sent']);self.assertIsNone(self.child.poll())

if __name__=='__main__':unittest.main()
