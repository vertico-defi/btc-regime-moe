"""Candidate ownership-aware risk monitor; no lifecycle or service authority.

The caller must supply a source-authenticated lifecycle observer. No such live
observer or production launcher is provided by this module. Its booleans are
inputs to policy, not evidence that an actual handover occurred.
"""
import asyncio,json,time
from pathlib import Path
from pilot_loop import append_event
from public_client import now_ms

LEGACY_ALERTS={'paper_process_unconfirmed','paper_identity_changed','missing_or_stale_panel_stat'}
def filter_sample(sample,ownership):
 if not isinstance(sample,dict) or not isinstance(sample.get('alerts'),list) or not isinstance(sample.get('warnings'),list):raise ValueError('invalid resource telemetry')
 if not isinstance(ownership,dict) or set(ownership)!={'phase','retirement_verified','ownership_verified','successor_heartbeat_fresh'} or any(type(ownership[k]) is not bool for k in ('retirement_verified','ownership_verified','successor_heartbeat_fresh')):raise ValueError('invalid lifecycle telemetry')
 phase=ownership['phase'];alerts=list(sample['alerts']);fatal=[]
 if phase=='before_retirement':
  fatal.append('active_successor_before_retirement')
  if sample.get('service_state')!='active' or sample.get('monitor_count')!=1 or 'paper_process_unconfirmed' in alerts:fatal.append('legacy_service_unexpectedly_unavailable')
 elif phase in ('bootstrapping','after_retirement'):
  if not ownership['retirement_verified'] or not ownership['ownership_verified']:fatal.append('handover_authorization_unverified')
  if phase=='after_retirement' and not ownership['successor_heartbeat_fresh']:fatal.append('successor_heartbeat_unconfirmed')
  if phase=='bootstrapping' and ownership['successor_heartbeat_fresh']:fatal.append('invalid_bootstrap_heartbeat_claim')
  if sample.get('service_state')!='inactive' or sample.get('monitor_count')!=0:fatal.append('legacy_inactive_and_absent_unconfirmed')
  if not fatal:
   alerts=[x for x in alerts if x not in LEGACY_ALERTS]
   if phase=='bootstrapping':alerts.append('successor_bootstrap_pending')
 elif phase=='rollback':fatal.append('rollback_requires_successor_drain')
 else:raise ValueError('unknown lifecycle phase')
 return {**sample,'alerts':alerts+fatal},fatal

async def operational_monitor(probe,risk,state,stop,folder,lifecycle):
 """Apply existing resource guard and additional fail-closed ownership checks."""
 previous=None
 while not stop.is_set():
  try:
   sample=await asyncio.to_thread(probe.read);ownership=await asyncio.to_thread(lifecycle.observe,sample);sample,fatal=filter_sample(sample,ownership)
   if ownership['phase']=='before_retirement':
    panel=json.loads((probe.live/'paper_state/panel.json').read_text());counters=(panel['missed'],panel['reconnects']);previous=counters
   else:counters=previous if previous is not None else (0,0)
   if fatal:risk.draining=True;risk.healthy=0
   state.update(risk.update(time.monotonic(),sample,counters));state['updated_monotonic']=time.monotonic()
   await asyncio.to_thread(append_event,folder,'operational_health.jsonl',{'utc_ms':now_ms(),'sample':sample,'lifecycle_phase':ownership['phase'],'allow_new':state['allow_new'],'draining':state['draining'],'alerts':state['alerts']})
  except Exception as exc:
   risk.draining=True;risk.healthy=0;state.update(allow_new=False,draining=True,alerts=['successor_operational_probe_'+type(exc).__name__],updated_monotonic=time.monotonic())
  try:await asyncio.wait_for(stop.wait(),timeout=2)
  except TimeoutError:pass
