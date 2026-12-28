"""Synthetic lifecycle scenarios; no service, wallet or real account access."""
import asyncio,json,os,sys,tempfile,time,types,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent));sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'gate_moe_forward_expanded/src'))
import successor_monitor as m
import successor_heartbeat as heartbeat
from live_risk import LiveRisk
def sample(**changes):return {'service_state':'active','monitor_count':1,'alerts':[],'warnings':[],**changes}
def ownership(phase='before_retirement',retirement=False,owner=False,heartbeat=False):return {'phase':phase,'retirement_verified':retirement,'ownership_verified':owner,'successor_heartbeat_fresh':heartbeat}
async def inline(fn,*args):return fn(*args)
class Policy(unittest.TestCase):
 def test_active_successor_before_retirement_is_fatal(self):
  _,fatal=m.filter_sample(sample(),ownership());self.assertIn('active_successor_before_retirement',fatal)
 def test_original_failure_before_handover_is_fatal(self):
  _,fatal=m.filter_sample(sample(service_state='inactive',monitor_count=0,alerts=['paper_process_unconfirmed']),ownership());self.assertIn('legacy_service_unexpectedly_unavailable',fatal)
 def test_verified_retirement_drops_only_legacy_alerts(self):
  s,f=m.filter_sample(sample(service_state='inactive',monitor_count=0,alerts=['paper_process_unconfirmed','paper_identity_changed','missing_or_stale_panel_stat','disk_headroom']),ownership('after_retirement',True,True,True));self.assertFalse(f);self.assertEqual(s['alerts'],['disk_headroom'])
 def test_authenticated_bootstrap_is_not_a_heartbeat_or_trading_permission(self):
  s,f=m.filter_sample(sample(service_state='inactive',monitor_count=0,alerts=['paper_process_unconfirmed','missing_or_stale_panel_stat']),ownership('bootstrapping',True,True,False));self.assertFalse(f);self.assertEqual(s['alerts'],['successor_bootstrap_pending'])
  _,f=m.filter_sample(sample(service_state='inactive',monitor_count=0),ownership('bootstrapping',True,True,True));self.assertIn('invalid_bootstrap_heartbeat_claim',f)
 def test_missing_stale_original_panel_after_retirement_is_not_required(self):
  for alerts in (['missing_or_stale_panel_stat'],['paper_process_unconfirmed','missing_or_stale_panel_stat']):
   s,f=m.filter_sample(sample(service_state='inactive',monitor_count=0,alerts=alerts),ownership('after_retirement',True,True,True));self.assertFalse(f);self.assertEqual(s['alerts'],[])
 def test_stale_successor_heartbeat_is_fatal(self):
  _,fatal=m.filter_sample(sample(service_state='inactive',monitor_count=0),ownership('after_retirement',True,True,False));self.assertIn('successor_heartbeat_unconfirmed',fatal)
 def test_unexpected_original_restart_is_fatal(self):
  _,fatal=m.filter_sample(sample(),ownership('after_retirement',True,True,True));self.assertIn('legacy_inactive_and_absent_unconfirmed',fatal)
 def test_rollback_forces_successor_drain(self):
  _,fatal=m.filter_sample(sample(),ownership('rollback',True,True,True));self.assertIn('rollback_requires_successor_drain',fatal)
 def test_unverified_ownership_or_resources_never_suppressed(self):
  for proof in (ownership('after_retirement',False,True,True),ownership('after_retirement',True,False,True)):
   s,f=m.filter_sample(sample(service_state='inactive',monitor_count=0,alerts=['missing_or_stale_panel_stat','memory_headroom'],warnings=['io_psi']),proof);self.assertTrue(f);self.assertIn('missing_or_stale_panel_stat',s['alerts']);self.assertIn('memory_headroom',s['alerts']);self.assertEqual(s['warnings'],['io_psi'])
class Monitor(unittest.IsolatedAsyncioTestCase):
 async def test_retired_path_never_reads_legacy_panel(self):
  stop=asyncio.Event();state={};risk=LiveRisk()
  class Probe:
   def read(self):stop.set();return sample(service_state='inactive',monitor_count=0,alerts=['paper_process_unconfirmed','missing_or_stale_panel_stat'])
  life=types.SimpleNamespace(observe=lambda s:ownership('after_retirement',True,True,True))
  with patch.object(m,'append_event'),patch.object(m.asyncio,'to_thread',inline):await m.operational_monitor(Probe(),risk,state,stop,Path('/nonexistent'),life)
  self.assertFalse(state['draining']);self.assertEqual(state['alerts'],[])
 async def test_unexpected_restart_immediately_disables_admission(self):
  stop=asyncio.Event();state={};risk=LiveRisk()
  class Probe:
   def read(self):stop.set();return sample()
  life=types.SimpleNamespace(observe=lambda s:ownership('after_retirement',True,True,True))
  with patch.object(m,'append_event'),patch.object(m.asyncio,'to_thread',inline):await m.operational_monitor(Probe(),risk,state,stop,Path('/nonexistent'),life)
  self.assertTrue(state['draining']);self.assertFalse(state['allow_new'])
 async def test_retirement_uses_checked_successor_heartbeat(self):
  stop=asyncio.Event();state={};risk=LiveRisk()
  class Probe:
   def read(self):stop.set();return sample(service_state='inactive',monitor_count=0,alerts=['missing_or_stale_panel_stat','paper_process_unconfirmed'])
  with tempfile.TemporaryDirectory() as td:
   panel=Path(td)/'panel.json';now=time.time();panel.write_text(json.dumps({'scope':'PAPER ACTIVE','running':True,'writer_pid':42,'last_slot_ms':int(now*1000)}))
   life=types.SimpleNamespace(observe=lambda s:ownership('after_retirement',True,True,heartbeat.check(panel,42,7,lambda p:{'pid':p,'ticks':7,'state':'S'})))
   with patch.object(m,'append_event'),patch.object(m.asyncio,'to_thread',inline):await m.operational_monitor(Probe(),risk,state,stop,Path('/nonexistent'),life)
  self.assertFalse(state['draining']);self.assertEqual(state['alerts'],[])
if __name__=='__main__':unittest.main()
