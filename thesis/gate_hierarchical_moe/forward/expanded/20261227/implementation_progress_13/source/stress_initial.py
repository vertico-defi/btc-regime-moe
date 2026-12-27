"""Short synthetic clock/account/journal stress; never a full acceptance rehearsal."""
import json,math,os,sys,time,uuid
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));from thin_path import load_candidate;from paper_core import Engine;from journal import Journal

def dec(v):return f'{v//10000}.{v%10000:04d}'
def main():
 models=load_candidate();roster=[x['key'] for x in json.loads((ROOT/'MODEL_INVENTORY.json').read_text())['labels']];mean,std=models.reference.head[42][:2];engine=Engine(models,roster,mean,std);folder=ROOT/'tmp/synthetic'/('stress_'+uuid.uuid4().hex);journal=Journal(folder,{'roster_count':len(roster),'scope':'synthetic_short_stress'},'synthetic');start_ms=1672531200000;slots=21001;decisions=[];tick_ms=[];max_size=0;begin=time.monotonic()
 try:
  for i in range(slots):
   t=start_ms+100*i;v=1000000+round(6000*math.sin(i*2*math.pi/997));quote={'bid':dec(v),'bid_size':str(1+i%5),'ask':dec(v+200),'ask_size':str(1+(i//3)%5),'mid':dec(v+100),'exchange_ms':t,'receive_ms':t,'id':i};started=time.perf_counter_ns();wall=lambda:t+int((time.perf_counter_ns()-started)/1e6);action,events=engine.tick(t,quote,wall);flush=bool(action or events or t%500==0);snapshot=engine.snapshot() if flush else None;journal.record(t,quote,action,events,snapshot,flush=flush);elapsed=(time.perf_counter_ns()-started)/1e6;tick_ms.append(elapsed)
   if action is not None:decisions.append({'elapsed_ms':elapsed,'ready_ms':action['finished_ms']-t,'on_time':action['on_time'],'predictions':len(action['predictions'])})
   if i%5000==0:
    size=sum(p.stat().st_size for p in folder.iterdir() if p.is_file());max_size=max(max_size,size);print(json.dumps({'stage':'synthetic_short_stress','slots':i+1,'total_slots':slots,'decisions':len(decisions),'elapsed_seconds':round(time.monotonic()-begin,1),'bytes':size}),flush=True)
  journal.flush(engine.snapshot());size=sum(p.stat().st_size for p in folder.iterdir() if p.is_file());max_size=max(max_size,size)
 finally:journal.close()
 verified=Journal(folder,{'roster_count':len(roster),'scope':'synthetic_short_stress'},'synthetic')
 try:
  if verified.restored!=engine.snapshot() or verified.db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('synthetic recovery mismatch')
  counts={'ticks':verified.db.execute('SELECT count(*) FROM ticks').fetchone()[0],'decisions':verified.db.execute('SELECT count(*) FROM decisions').fetchone()[0],'events':verified.db.execute('SELECT count(*) FROM events').fetchone()[0]}
 finally:verified.close()
 if counts['ticks']!=slots or len(decisions)<5 or counts['decisions']!=len(decisions):raise ValueError('short stress count mismatch')
 arr=np.asarray(tick_ms);value={'status':'pass_short_synthetic_stress_only','scope':'synthetic_only','slot_count':slots,'simulated_seconds':slots/10,'candidate_accounts':len(roster),'decision_count':len(decisions),'on_time_decisions':sum(x['on_time'] for x in decisions),'decision_max_ms':max(x['elapsed_ms'] for x in decisions),'readiness_max_ms':max(x['ready_ms'] for x in decisions),'tick_p99_ms':float(np.quantile(arr,.99)),'tick_max_ms':float(arr.max()),'tick_over_100ms':int(np.count_nonzero(arr>=100)),'sqlite_counts':counts,'size_bytes_end':size,'size_bytes_peak_sampled':max_size,'elapsed_seconds':round(time.monotonic()-begin,3),'recovery':'pass','fixture':str(folder),'limitations':['Only a short synthetic stress: not 1000 decision batches, real-time feed, active dashboard, full recovery acceptance or production evidence.','Space growth from this short simulation cannot establish 24-hour or 30/90-day runway.']};p=ROOT/'receipts/PARTIAL_SHORT_STRESS.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(value,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(value),flush=True)
if __name__=='__main__':main()
