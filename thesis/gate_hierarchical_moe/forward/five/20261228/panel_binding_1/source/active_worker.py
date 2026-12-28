"""Candidate active paper worker core; no launcher or account-enrollment path.

Only a previously authenticated, armed journal or standby can be adopted.
This module provides no handover authority or access to order endpoints.
"""
import asyncio,os,shutil,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT.parent/'gate_moe_forward_expanded/src'))
from active_processor import ActiveProcessor
from book import Tape
from cohort_loop import panel
from live_risk import LiveRisk
from pilot_loop import append_event
from successor_monitor import operational_monitor,filter_sample
from production_cohort_journal import CohortJournal
from production_journal import encode
from public_client import collect,close_reader,now_ms
from storage_monitor import protected_reserve

_ADOPTION_TOKEN=object()
async def ownership_preflight(probe,lifecycle):
 sample=await asyncio.to_thread(probe.read);ownership=await asyncio.to_thread(lifecycle.observe,sample);sample,fatal=filter_sample(sample,ownership)
 allowed_bootstrap=ownership['phase']=='bootstrapping' and sample['alerts']==['successor_bootstrap_pending']
 if ownership['phase'] not in ('bootstrapping','after_retirement') or fatal or (sample['alerts'] and not allowed_bootstrap) or sample['warnings']:raise ValueError('active ownership and resource preflight failed')
 if lifecycle.assert_owner() is not True:raise ValueError('exclusive ownership is not established')

class StandbyAdoption:
 """One-shot transfer of the actual journal and reader; fixture scope only."""
 def __init__(self,processor,tape,reader,collector_stop,active,stats,standby_monitor,lifecycle,token):
  if token is not _ADOPTION_TOKEN:raise ValueError('standby adoption must be prepared with ownership verification')
  self.processor=processor;self.tape=tape;self.reader=reader;self.collector_stop=collector_stop;self.active=active;self.stats=stats;self.standby_monitor=standby_monitor;self.lifecycle=lifecycle;self.claimed=False
 def claim(self,folder,signature,models,lifecycle):
  p=self.processor;j=getattr(p,'journal',None);engine=getattr(p,'engine',None)
  if self.claimed or lifecycle is not self.lifecycle or not isinstance(p,ActiveProcessor) or not isinstance(j,CohortJournal) or j.folder!=folder or j.session_id is None or j.db.in_transaction or p.failed or p.draining:raise ValueError('invalid or previously claimed standby adoption')
  if j.get('signature')!=encode({'scope':'production','signature':signature}) or engine.models is not models or engine.last!=j.last or j.restored_cohorts!=engine.snapshot() or engine.faulted or engine.cohorts or engine.pending!={'five':['VOL','NET','FIX','GATE','REG']}:raise ValueError('standby journal, roster or model identity mismatch')
  if engine.models.hmm.t is not None or engine.models.hmm.q is not None:raise ValueError('armed standby has advanced its regime filter')
  if not callable(getattr(self.tape,'at',None)) or not isinstance(self.reader,asyncio.Task) or self.reader.done() or not isinstance(self.collector_stop,asyncio.Event) or self.collector_stop.is_set() or not isinstance(self.active,dict) or not isinstance(self.stats,dict) or any(type(self.stats.get(k)) is not int or self.stats[k]<0 for k in ('accepted','reconnects')):raise ValueError('standby reader is not transferable')
  if not isinstance(self.standby_monitor,asyncio.Task) or not self.standby_monitor.done() or self.standby_monitor.cancelled() or self.standby_monitor.exception() is not None:raise ValueError('standby monitor has not stopped cleanly')
  self.claimed=True;return j,p,self.tape,self.reader,self.collector_stop,self.active,self.stats

async def prepare_standby_adoption(folder,recorder,engine,plan,tape,reader,collector_stop,active,stats,standby_monitor,probe,lifecycle):
 """Verify fixture ownership before arming, then preserve the existing reader."""
 folder=Path(folder).absolute();base=ROOT/'tmp/synthetic'
 if getattr(lifecycle,'scope',None)!='synthetic_fixture_only' or base not in folder.parents or folder.resolve()!=folder or folder.is_symlink():raise ValueError('only isolated synthetic lifecycle is currently verified')
 if not isinstance(standby_monitor,asyncio.Task) or not standby_monitor.done() or standby_monitor.cancelled() or standby_monitor.exception() is not None:raise ValueError('standby monitor has not stopped cleanly')
 if not isinstance(reader,asyncio.Task) or reader.done() or not isinstance(collector_stop,asyncio.Event) or collector_stop.is_set() or not callable(getattr(tape,'at',None)) or not isinstance(active,dict) or not isinstance(stats,dict) or any(type(stats.get(k)) is not int or stats[k]<0 for k in ('accepted','reconnects')):raise ValueError('standby reader is not transferable')
 if not isinstance(getattr(recorder,'journal',None),CohortJournal) or recorder.journal.folder!=folder:raise ValueError('standby journal identity differs')
 await ownership_preflight(probe,lifecycle)
 recorder.attach(engine,plan)
 if lifecycle.assert_owner() is not True:raise RuntimeError('ownership lost after standby arm; recovery review required')
 processor=ActiveProcessor.adopt_armed(recorder.journal,engine)
 return StandbyAdoption(processor,tape,reader,collector_stop,active,stats,standby_monitor,lifecycle,_ADOPTION_TOKEN)

async def run_active(folder,signature,models,mean,std,probe,connect,stop,drain_bytes,*,lifecycle,max_seconds=None,adoption=None,panel_folder=None):
 if not callable(getattr(lifecycle,'observe',None)) or not callable(getattr(lifecycle,'assert_owner',None)):raise ValueError('authenticated lifecycle and ownership observer is required')
 folder=Path(folder).absolute();base=ROOT/'tmp/synthetic'
 if getattr(lifecycle,'scope',None)!='synthetic_fixture_only' or base not in folder.parents or folder.resolve()!=folder or folder.is_symlink():raise ValueError('only isolated synthetic lifecycle is currently verified')
 panel_folder=folder if panel_folder is None else Path(panel_folder).absolute()
 if hasattr(lifecycle,'panel') and Path(lifecycle.panel).absolute()!=panel_folder/'panel.json':raise ValueError('active panel does not match authenticated lifecycle')
 if panel_folder!=folder:
  if panel_folder.parent!=folder/'panels' or panel_folder.resolve()!=panel_folder or panel_folder.is_symlink() or panel_folder.stat().st_uid!=os.getuid() or panel_folder.stat().st_mode&0o077 or getattr(lifecycle,'panel',None)!=panel_folder/'panel.json':raise ValueError('unsafe or unbound active panel generation')
 if type(drain_bytes) is not int or drain_bytes<=0 or (max_seconds is not None and (type(max_seconds) not in (int,float) or max_seconds<=0)):raise ValueError('invalid active duration or drain allowance')
 await ownership_preflight(probe,lifecycle)
 if adoption is not None and not isinstance(adoption,StandbyAdoption):raise ValueError('invalid standby adoption')
 if adoption is None:
  journal=CohortJournal(folder,signature,'production');processor=None;tape=None;reader=None;collector_stop=asyncio.Event();active={};stats={'accepted':0,'reconnects':0}
 else:journal,processor,tape,reader,collector_stop,active,stats=adoption.claim(folder,signature,models,lifecycle)
 normal=False;drained=False;monitor_stop=asyncio.Event();monitor=None
 try:
  if adoption is None:processor=ActiveProcessor(journal,models,mean,std);tape=Tape()
  risk=LiveRisk();risk_state={'allow_new':False,'draining':False,'alerts':['initializing'],'updated_monotonic':time.monotonic()}
  fields=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split();identity={'pid':os.getpid(),'start_ticks':int(fields[19]),'session_id':journal.session_id};append_event(folder,'process_events.jsonl',{'utc_ms':now_ms(),'event':'start' if adoption is None else 'standby_to_active','scope':'active',**identity})
  if adoption is None:reader=asyncio.create_task(collect(tape,connect,collector_stop,active,stats,lambda row:append_event(folder,'feed_events.jsonl',row)))
  monitor=asyncio.create_task(operational_monitor(probe,risk,risk_state,monitor_stop,folder,lifecycle));deadline=None if max_seconds is None else time.monotonic()+max_seconds;target=(now_ms()//100+1)*100;next_disk=0.;drain_started=None
  if journal.last is not None and target<=journal.last:raise ValueError('clock moved backward across active restart')
  while True:
   await asyncio.sleep(max(0,(target-now_ms())/1000));t=now_ms()//100*100
   if t<target-100:raise ValueError('clock moved backward')
   if t<target:continue
   if reader.done():reader.result();raise RuntimeError('active public reader stopped unexpectedly')
   if monitor.done() or time.monotonic()-risk_state['updated_monotonic']>4:risk.draining=True;risk_state.update(allow_new=False,draining=True,alerts=['operational_monitor_unavailable'])
   if time.monotonic()>=next_disk:
    next_disk=time.monotonic()+1
    if shutil.disk_usage(folder).free<protected_reserve()+drain_bytes:risk.draining=True;risk_state.update(allow_new=False,draining=True,alerts=['disk_drain_allowance_reached'])
   drain=stop.is_set() or (deadline is not None and time.monotonic()>=deadline) or risk_state['draining']
   if drain and drain_started is None:drain_started=time.monotonic();processor.begin_drain()
   if lifecycle.assert_owner() is not True:raise RuntimeError('exclusive ownership lost; stop for recovery review')
   processor.tick(t,tape.at(t),now_ms,allow_new=risk_state['allow_new'] and not drain)
   if t%500==0:panel(panel_folder,{'scope':'PAPER ACTIVE','writer_pid':os.getpid(),'running':True,'last_slot_ms':t,'cohorts':{k:{'t0':v['t0'],'accounts':len(v['accounts'])} for k,v in processor.engine.cohorts.items()},'missed':processor.engine.missed,'decisions':processor.engine.decisions,'faulted':processor.engine.faulted,'accepted_messages':stats['accepted'],'reconnects':stats['reconnects'],'duplicates':tape.duplicates,'rejected':tape.rejected,'risk':risk_state})
   if drain:
    if processor.flat():drained=True;break
    if time.monotonic()-drain_started>660:break
   target=t+100
  if drained:
   processor.close_clean();processor=None;normal=True
  else:raise RuntimeError('active paper worker could not drain flat')
  panel(panel_folder,{'scope':'PAPER ACTIVE','writer_pid':os.getpid(),'running':False,'last_slot_ms':t,'risk':risk_state,'normal_drain':True})
  return {'status':'active_paper_clean_drain','last_timestamp_ms':t,'feed':stats}
 finally:
  monitor_stop.set()
  try:
   if reader is not None:await close_reader(reader,collector_stop,active)
   if monitor is not None:await monitor
  finally:
   try:
    if 'identity' in locals():append_event(folder,'process_events.jsonl',{'utc_ms':now_ms(),'event':'loop_exit','normal_drain':normal,'scope':'active',**identity})
   finally:
    if processor is not None:processor.abort()
    elif not normal:journal.close()
