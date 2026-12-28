"""Parent guard using a real fixture child, lock and synthetic evidence."""
import hashlib,json,subprocess,sys,time,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
import guard4b,service_identity
from final_checkpoint_identity import _capture
from supervisor_lifecycle import ExternalRetirementEvidence,ParentGuard
from supervisor_transition_guard import SupervisorTransitionGuard
from owned_child_monitor import OwnedChildMonitor
import test_production_lifecycle as fixture_module

class Tests(unittest.TestCase):
 def test_parent_independently_verifies_child_lease_and_heartbeat(self):
  fixture=fixture_module.Tests();fixture.setUp();fixture.lease.close();holder=None;root=fixture.root;lock=root/'writer.lock';script=HERE/'synthetic_successor_holder.py';worker_args=(str(script),str(root));ready=root/'holder.json';panel=root/'panel.json'
  try:
   holder=subprocess.Popen([sys.executable,'-I','-B',str(script),str(root)],cwd=root,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
   for _ in range(100):
    if ready.is_file():break
    time.sleep(.05)
   ident=json.loads(ready.read_text());pid=ident['pid'];ticks=ident['ticks']
   observe=lambda:service_identity.observe_retired_external(fixture.service.unit,root,fixture.args,lock,pid,ticks,root,worker_args,require_disabled=False)
   self.assertEqual(observe()['owner_pid'],pid)
   binding={k:fixture.interim[k] for k in ('cutoff_ms','snapshot_sha256','manifest_sha256')};receipt=root/'evidence/external_identity.json'
   _capture(fixture.dbpath,receipt,60000,observe,fixture.sources,expected_signature=fixture.interim['signature'],expected_sources=fixture.interim['source_sha256'],interim_binding=binding)
   evidence=ExternalRetirementEvidence(fixture.service.unit,root,fixture.args,lock,pid,ticks,root,worker_args,fixture.dbpath,receipt,hashlib.sha256(receipt.read_bytes()).hexdigest(),fixture.interim,fixture.sources,require_disabled=False)
   parent=ParentGuard(evidence,panel,pid,ticks,guard4b.identity);sample={'service_state':'inactive','monitor_count':0,'alerts':['paper_process_unconfirmed','paper_identity_changed','missing_or_stale_panel_stat'],'warnings':[]}
   policy=SupervisorTransitionGuard(pid,ticks,guard4b.identity,lambda:{'status':'active_writer_identity_and_lock_verified_only','pid':17})
   clock=[0.];monitor=OwnedChildMonitor(holder,ticks,guard4b.identity,policy,monotonic=lambda:clock[0])
   pre={'service_state':'active','service_main_pid':17,'monitor_count':1,'alerts':[],'warnings':[]};self.assertEqual(policy.before_retirement(pre)['status'],'standby_guard_healthy_only')
   self.assertEqual(policy.before_retirement({**pre,'service_state':'inactive'})['status'],'guard_unhealthy')
   detail=policy.before_retirement({**pre,'alerts':['swap_pressure'],'warnings':['memory_probe']});self.assertIn('swap_pressure',detail['alerts']);self.assertIn('telemetry_gap_memory_probe',detail['alerts'])
   filtered,fatal=parent.observe(sample);self.assertEqual(fatal,[]);self.assertEqual(filtered['alerts'],['successor_bootstrap_pending'])
   malformed,fatal=parent.observe(None);self.assertIn('external_lifecycle_unconfirmed',fatal);self.assertEqual(malformed['warnings'],[])
   boot=monitor.tick(sample,parent=parent);self.assertEqual(boot['status'],'bootstrap_wait_only');self.assertFalse(boot['allow_new'])
   (root/'emit_panel').write_text('synthetic request\n')
   for _ in range(100):
    if panel.is_file():break
    time.sleep(.05)
   filtered,fatal=parent.observe(sample);self.assertEqual(fatal,[]);self.assertEqual(filtered['alerts'],[]);self.assertTrue(parent.seen)
   healthy=monitor.tick(sample,parent=parent);self.assertEqual(healthy['status'],'active_guard_healthy_only');self.assertFalse(healthy['allow_new'])
   self.assertEqual(monitor.tick(sample)['status'],'guard_unhealthy');self.assertEqual(monitor.tick(sample,parent=parent)['status'],'active_guard_healthy_only')
   pressure={**sample,'alerts':sample['alerts']+['memory_pressure']};self.assertIn('memory_pressure',parent.observe(pressure)[0]['alerts'])
   self.assertEqual(monitor.tick(pressure,parent=parent)['status'],'guard_unhealthy');self.assertEqual(monitor.tick(sample,parent=parent)['status'],'active_guard_healthy_only')
   fixture.service.create();self.assertIn('handover_authorization_unverified',parent.observe(sample)[1]);self.assertEqual(monitor.tick(sample,parent=parent)['status'],'guard_unhealthy');fixture.service.stop();self.assertEqual(monitor.tick(sample,parent=parent)['status'],'active_guard_healthy_only')
   time.sleep(3.1);self.assertIn('successor_heartbeat_unconfirmed',parent.observe(sample)[1]);self.assertEqual(monitor.tick(sample,parent=parent)['status'],'guard_unhealthy');clock[0]=10.1
   self.assertEqual(monitor.tick(sample,parent=parent)['status'],'child_graceful_drain_requested');holder.wait(timeout=5);self.assertFalse(evidence.fast())
  finally:
   if holder is not None and holder.poll() is None:holder.terminate();holder.wait(timeout=5)
   fixture.tearDown()

if __name__=='__main__':unittest.main()
