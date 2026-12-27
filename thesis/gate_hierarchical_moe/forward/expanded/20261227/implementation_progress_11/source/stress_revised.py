"""Accelerated synthetic account and journal stress; not a full acceptance rehearsal."""
import hashlib,json,math,os,subprocess,sys,time,uuid
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));from thin_path import load_candidate;from paper_core import Engine;from journal import Journal;from reference_roster import ReferenceRoster,REFERENCE_SOURCE

def dec(v):return f'{v//10000}.{v%10000:04d}'
def source_hashes():
 names=('stress_revised.py','guarded_tests.py','guard4b.py','thin_path.py','paper_core.py','journal.py','reference_roster.py','dashboard_fixture.py','account.py','features.py','features4a.py','signals6a.py','regime.py','frozen.py','experts.py','economic.py','expanded4a.py','crossed.py','phase2.py','phase3more.py','entry3d.py','regime1e.py','early_models.py')
 paths=[*(HERE/n for n in names),ROOT/'MODEL_INVENTORY.json',ROOT/'space_budget.json']
 return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}
def main():
 before=source_hashes();models=load_candidate();roster=[x['key'] for x in json.loads((ROOT/'MODEL_INVENTORY.json').read_text())['labels']]+list(REFERENCE_SOURCE);mean,std=models.reference.head[42][:2]
 if len(roster)!=639 or len(set(roster))!=639:raise ValueError('incomplete synthetic candidate roster')
 engine=Engine(ReferenceRoster(models),roster,mean,std);folder=ROOT/'tmp/synthetic'/('stress_revised_'+uuid.uuid4().hex);journal=Journal(folder,{'roster_count':len(roster),'scope':'synthetic_1000_stress'},'synthetic');journal.start_session();start_ms=1672531200000;slots=750001;decisions=[];tick_ms=[];max_size=0;begin=time.monotonic();viewer=None;viewer_log=None
 try:
  for i in range(slots):
   t=start_ms+100*i;v=1000000+round(6000*math.sin(i*2*math.pi/997));quote={'bid':dec(v),'bid_size':str(1+i%5),'ask':dec(v+200),'ask_size':str(1+(i//3)%5),'mid':dec(v+100),'exchange_ms':t,'receive_ms':t,'id':i};started=time.perf_counter_ns();wall=lambda:t+int((time.perf_counter_ns()-started)/1e6);action,events=engine.tick(t,quote,wall);flush=bool(action or events or t%500==0);snapshot=engine.snapshot() if flush else None;journal.record(t,quote,action,events,snapshot,flush=flush);elapsed=(time.perf_counter_ns()-started)/1e6;tick_ms.append(elapsed)
   if action is not None:decisions.append({'elapsed_ms':elapsed,'ready_ms':action['finished_ms']-t,'on_time':action['on_time'],'predictions':len(action['predictions'])})
   if i==0:
    viewer_log=(folder/'synthetic_dashboard.log').open('w');viewer=subprocess.Popen([sys.executable,'-I','-B',str(HERE/'dashboard_fixture.py'),str(folder),'--follow'],stdout=viewer_log,stderr=subprocess.STDOUT)
   if i and i%100000==0:
    if viewer.poll() is not None:raise ValueError('synthetic viewer exited')
    snapshot=engine.snapshot();journal.flush(snapshot);journal.end_session(True);journal.close();journal=Journal(folder,{'roster_count':len(roster),'scope':'synthetic_1000_stress'},'synthetic')
    if journal.restored!=snapshot:raise ValueError('intermediate journal recovery mismatch')
    engine=Engine(ReferenceRoster(models),roster,mean,std,restored=journal.restored);journal.start_session()
   if i%10000==0:
    size=sum(p.stat().st_size for p in folder.iterdir() if p.is_file());max_size=max(max_size,size);print(json.dumps({'stage':'synthetic_1000_stress','slots':i+1,'total_slots':slots,'decisions':len(decisions),'elapsed_seconds':round(time.monotonic()-begin,1),'bytes':size}),flush=True)
  if viewer is None or viewer.poll() is not None:raise ValueError('synthetic dashboard did not remain running')
  journal.flush(engine.snapshot());journal.end_session(True);size=sum(p.stat().st_size for p in folder.iterdir() if p.is_file());max_size=max(max_size,size)
 finally:
  journal.close()
  if viewer is not None:
   viewer.terminate();viewer.wait(timeout=5)
  if viewer_log is not None:viewer_log.close()
 verified=Journal(folder,{'roster_count':len(roster),'scope':'synthetic_1000_stress'},'synthetic')
 try:
  if verified.restored!=engine.snapshot() or verified.db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('synthetic recovery mismatch')
  counts={'ticks':verified.db.execute('SELECT count(*) FROM ticks').fetchone()[0],'decisions':verified.db.execute('SELECT count(*) FROM decisions').fetchone()[0],'events':verified.db.execute('SELECT count(*) FROM events').fetchone()[0]}
 finally:verified.close()
 if counts['ticks']!=slots or len(decisions)<1000 or counts['decisions']!=len(decisions):raise ValueError('stress count mismatch')
 if before!=source_hashes():raise ValueError('source changed during synthetic stress')
 if any(not x['on_time'] or x['predictions']!=len(roster) or x['elapsed_ms']>=100 for x in decisions):raise ValueError('synthetic decision deadline or roster failure')
 if float(np.quantile([x['elapsed_ms'] for x in decisions],.99))>=75:raise ValueError('synthetic p99 exceeds rehearsal target')
 arr=np.asarray(tick_ms);batches=np.asarray([x['elapsed_ms'] for x in decisions]);value={'status':'pass_revised_synthetic_stress_only','scope':'synthetic_only','slot_count':slots,'simulated_seconds':slots/10,'candidate_accounts':len(roster),'decision_count':len(decisions),'on_time_decisions':sum(x['on_time'] for x in decisions),'decision_p50_ms':float(np.quantile(batches,.5)),'decision_p95_ms':float(np.quantile(batches,.95)),'decision_p99_ms':float(np.quantile(batches,.99)),'decision_max_ms':float(batches.max()),'decision_over_100ms':int(np.count_nonzero(batches>=100)),'readiness_max_ms':max(x['ready_ms'] for x in decisions),'tick_p99_ms':float(np.quantile(arr,.99)),'tick_max_ms':float(arr.max()),'tick_over_100ms':int(np.count_nonzero(arr>=100)),'sqlite_counts':counts,'size_bytes_end':size,'size_bytes_peak_sampled':max_size,'elapsed_seconds':round(time.monotonic()-begin,3),'recovery':'pass','fixture':str(folder),'source_sha256':before,'limitations':['Synthetic stress only; production service, public feed and full recovery acceptance remain unverified.','Space growth from accelerated synthetic replay cannot establish 24-hour or 30/90-day runway.']};p=ROOT/'receipts/PARTIAL_1000_STRESS_REVISED.json';fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(value,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(value),flush=True)
if __name__=='__main__':main()
