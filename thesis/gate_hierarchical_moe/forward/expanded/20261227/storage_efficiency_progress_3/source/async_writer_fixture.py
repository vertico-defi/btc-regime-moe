"""Synthetic-only bounded writer-process experiment with fail-closed admission."""
import json,multiprocessing,os,queue,sys,time,traceback,zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
from cohort_engine import CohortEngine
from compact_recovery_fixture import CompactFixture,encode
PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python';ROSTER=[f'fixture_{i:03d}' for i in range(33)];MAX_MESSAGE=1024*1024
class Models:
 def infer(self,row):return {'state':[1,0,0,0,0,0],'state_reset':False,'predictions':{k:{'call':(1 if i%7==0 else 0),'direction':.6 if i%7==0 else .5} for i,k in enumerate(ROSTER)}}
def quote(t):return {'bid':'100','ask':'102','bid_size':'1','ask_size':'1','mid':'101','exchange_ms':t,'receive_ms':t,'id':t}
def enqueue(work,message):
 if not isinstance(message,bytes) or len(message)>MAX_MESSAGE:raise ValueError('synthetic message exceeds bounded capacity')
 try:work.put_nowait(message)
 except queue.Full:raise RuntimeError('synthetic writer backlog full; fail closed')
def writer(folder,work,ack,status,stall_after,stall_seconds):
 if not sys.flags.isolated or not sys.flags.dont_write_bytecode:status.value=-1;return
 journal=None
 try:
  journal=CompactFixture(folder,ROSTER);status.value=1;n=0
  while True:
   raw=work.get()
   if raw is None:break
   message=json.loads(raw);n+=1
   if n==stall_after:time.sleep(stall_seconds)
   journal.record(message['t'],message['quote'],message['action'],message['events'],message['state'])
   if journal.pending_since_commit==0:ack.value=journal.last
  journal.flush();ack.value=journal.last;status.value=2
 except BaseException:
  status.value=-1
  with (Path(folder)/'synthetic_writer_error.log').open('w') as f:traceback.print_exc(file=f)
 finally:
  if journal is not None:journal.close()

def run(folder,stall_seconds=1.2,ticks=35,kill_after=None):
 folder=Path(folder).absolute();base=ROOT/'tmp/synthetic'
 if base not in folder.parents or folder.resolve()!=folder or type(ticks) is not int or ticks<20 or ticks>100 or not 0<=stall_seconds<=2 or (kill_after is not None and (type(kill_after) is not int or not 10<=kill_after<ticks)):raise ValueError('unsafe synthetic async fixture')
 e=CohortEngine(Models(),[0]*3,[1]*3);e.arm('fixture',ROSTER);j=CompactFixture(folder,ROSTER,initial=e.snapshot())
 try:
  for t in range(0,1859000,100):
   q=quote(t);action,events=e.tick(t,q,lambda:t);snapshot=e.snapshot() if t%60000==59900 or t%86400000==0 else None;j.record(t,q,action,events,snapshot)
  j.flush()
  if encode(j.recover())!=encode(e.snapshot()):raise ValueError('synthetic prefill recovery mismatch')
 finally:j.close()
 ctx=multiprocessing.get_context('spawn');work=ctx.Queue(maxsize=64);ack=ctx.Value('q',e.last);status=ctx.Value('i',0);p=ctx.Process(target=writer,args=(str(folder),work,ack,status,6,stall_seconds));p.start();deadline=time.monotonic()+15
 while status.value==0 and p.is_alive() and time.monotonic()<deadline:time.sleep(.02)
 if status.value!=1:
  if p.is_alive():p.terminate();p.join(timeout=5)
  raise RuntimeError('synthetic writer did not start')
 timings=[];blocked=0;blocked_decisions=0;max_lag=0;began=time.monotonic();expected=None;drained=False;history={e.last:e.snapshot()}
 try:
  for i in range(ticks):
   target=began+i*.1;time.sleep(max(0,target-time.monotonic()))
   if time.monotonic()-target>=.1:raise RuntimeError('synthetic clock missed a scheduled slot')
   t=e.last+100;durable=ack.value;lag=t-durable;max_lag=max(max_lag,lag);allow=0<=lag<=500
   if not allow:blocked+=1
   began_tick=time.perf_counter_ns();q=quote(t);action,events=e.tick(t,q,lambda:t+int((time.perf_counter_ns()-began_tick)/1e6),allow_new=allow);state=e.snapshot() if t%60000==59900 or t%86400000==0 else None
   if action is not None and not action['risk_allowed']:blocked_decisions+=1
   message=encode({'t':t,'quote':q,'action':action,'events':events,'state':state})
   enqueue(work,message)
   if status.value<0 or not p.is_alive():raise RuntimeError('synthetic writer failed')
   if kill_after is not None:history[t]=e.snapshot()
   timings.append((time.perf_counter_ns()-began_tick)/1e6)
   if kill_after is not None and i==kill_after:
    last_ack=ack.value;p.kill();p.join(timeout=10)
    if p.is_alive() or p.exitcode!=-9:raise RuntimeError('synthetic writer did not terminate')
    journal=CompactFixture(folder,ROSTER)
    try:
     cursor=journal.last;restored=journal.recover()
     if cursor not in history or encode(restored)!=encode(history[cursor]) or cursor<last_ack:raise ValueError('synthetic async crash recovery mismatch')
     recovered=CohortEngine(Models(),[0]*3,[1]*3,restored=restored);next_t=t+500;gap_slots=(next_t-cursor)//100-1;first=[]
     for tick in range(next_t,next_t+500,100):
      q=quote(tick);a,events=recovered.tick(tick,q,lambda:tick,allow_new=False);state=recovered.snapshot() if tick%60000==59900 or tick%86400000==0 else None;journal.record(tick,q,a,events,state)
      if tick==next_t:first=events
     if gap_slots<1 or not any(x['event']=='gap_start' for x in first) or any(x['event']=='entry' for x in first):raise ValueError('synthetic async gap handling mismatch')
     journal.flush()
     if encode(journal.recover())!=encode(recovered.snapshot()):raise ValueError('synthetic post-gap recovery mismatch')
    finally:journal.close()
    return {'status':'pass_synthetic_async_writer_crash_only','accounts':len(ROSTER),'producer_ticks':i+1,'last_ack_ms':last_ack,'recovered_cursor_ms':cursor,'explicit_missing_slots':gap_slots,'max_durable_lag_ms':max_lag,'writer_exitcode':p.exitcode,'limitations':['Synthetic writer-process kill and gap recovery only; not a live service, production admission or power-loss proof.']}
  expected=e.snapshot();work.put(None,timeout=10);p.join(timeout=20)
  if p.is_alive() or p.exitcode!=0 or status.value!=2:raise RuntimeError('synthetic writer did not drain')
  drained=True
  journal=CompactFixture(folder,ROSTER)
  try:
   recovered=journal.recover()
   if encode(recovered)!=encode(expected) or journal.last!=e.last:raise ValueError('synthetic async recovery mismatch')
  finally:journal.close()
  if stall_seconds and (blocked==0 or blocked_decisions==0):raise ValueError('synthetic stalled writer did not block a decision')
  return {'status':'pass_synthetic_bounded_async_writer_only','accounts':len(ROSTER),'ticks':ticks,'safety_blocked_ticks':blocked,'safety_blocked_decisions':blocked_decisions,'max_durable_lag_ms':max_lag,'clock_max_ms':max(timings),'writer_exitcode':p.exitcode,'limitations':['Synthetic 33-account fixture with an injected writer stall; not a live feed, full roster, service or production admission proof.','Bounded-queue failure and longer independent crash recovery require separate tests.','A stalled writer suppresses new entries in this fixture; production drain and resource behavior remain unverified.']}
 finally:
  if p.is_alive():p.terminate();p.join(timeout=5)
  if not drained:work.cancel_join_thread()
  work.close()
  if drained:work.join_thread()
if __name__=='__main__':
 if Path(sys.executable).resolve()!=PY.resolve() or len(sys.argv)!=2:raise ValueError('synthetic fixture directory required')
 print(json.dumps(run(sys.argv[1]),sort_keys=True),flush=True)
