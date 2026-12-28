"""Run one isolated synthetic connected worker session; no live services."""
import asyncio,hashlib,json,sys,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE));sys.path.insert(0,str(HERE.parents[1]/'gate_moe_forward_expanded/src'))
import guard4b,production_journal as pj
import active_worker as worker
from lifecycle_provider_fixture import SyntheticLifecycle
from cooperative_lease_fixture import Lease,ROOT
from test_production_integration import Model,ROSTER
async def run(folder,receipt_hash,mode='normal',generation=False):
 folder=Path(folder).absolute();base=ROOT/'tmp/synthetic'
 if folder.parent!=base or folder.resolve()!=folder or folder.is_symlink() or mode not in ('normal','lose_lock','hold'):raise ValueError('synthetic runner folder required')
 pj.ROOT=folder;target=folder/'production/run';sample={'service_state':'inactive','monitor_count':0,'alerts':['paper_process_unconfirmed','missing_or_stale_panel_stat'],'warnings':[]}
 panel_folder=target
 if generation:
  parent=target/'panels';parent.mkdir(mode=0o700,exist_ok=True);panel_folder=parent/uuid.uuid4().hex;panel_folder.mkdir(mode=0o700)
 lock=Lease(folder/'writer.lock',lambda:hashlib.sha256((folder/'retirement.json').read_bytes()).hexdigest()==receipt_hash,lambda:sample);life=SyntheticLifecycle(folder,lock,receipt_hash,guard4b.identity,panel_path=panel_folder/'panel.json')
 class Probe:
  def read(self):return sample
 async def collect(tape,connect,stop,active,stats,sink):await stop.wait()
 async def close_reader(task,stop,active):stop.set();await task
 worker.collect=collect;worker.close_reader=close_reader
 stop=asyncio.Event();signature={'schema':'five_production_v1','roster':list(ROSTER)}
 async def wait_for_heartbeat():
  for _ in range(80):
   await asyncio.sleep(.05)
   if life.observe(sample)['successor_heartbeat_fresh']:
    if mode=='lose_lock':
     (folder/'writer.lock').rename(folder/'writer.original.lock');(folder/'writer.lock').write_text('synthetic replacement\n')
    elif mode=='hold':
     print(json.dumps({'status':'synthetic_heartbeat_ready','pid':__import__('os').getpid()}),flush=True);await asyncio.to_thread(sys.stdin.readline);stop.set()
    else:stop.set()
    return
  raise RuntimeError('synthetic worker did not produce actual heartbeat')
 watcher=asyncio.create_task(wait_for_heartbeat())
 try:
  try:result=await worker.run_active(target,signature,Model(),[0]*3,[1]*3,Probe(),None,stop,1,lifecycle=life,max_seconds=6,panel_folder=panel_folder)
  except RuntimeError as exc:
   if mode!='lose_lock' or 'ownership lost' not in str(exc):raise
   await watcher;print(json.dumps({'status':'synthetic_ownership_loss_stopped','heartbeat_verified':life.seen,'scope':'synthetic_only'}),flush=True);return
  await watcher
  if mode not in ('normal','hold') or not life.seen:raise ValueError('synthetic heartbeat not verified')
  print(json.dumps({'status':result['status'],'heartbeat_verified':life.seen,'scope':'synthetic_only','panel':str(panel_folder/'panel.json')}),flush=True)
 finally:
  if not watcher.done():watcher.cancel()
  await asyncio.gather(watcher,return_exceptions=True);lock.close()
if __name__=='__main__':asyncio.run(run(sys.argv[1],sys.argv[2],sys.argv[3] if len(sys.argv)>3 else 'normal',len(sys.argv)>4 and sys.argv[4]=='generation'))
