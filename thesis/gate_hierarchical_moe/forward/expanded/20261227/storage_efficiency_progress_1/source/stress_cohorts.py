"""Synthetic additive-cohort load, persistence and recovery; no live feed."""
import hashlib,json,math,os,subprocess,sys,time,uuid
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE));from thin_path import load_candidate;from cohort_engine import CohortEngine;from scoped_cohort_journal import ScopedCohortJournal;from reference_roster import ReferenceRoster,REFERENCE_SOURCE

def dec(v):return f'{v//10000}.{v%10000:04d}'
def source_hashes():
 names=('stress_cohorts.py','guarded_followup.py','guard4b.py','thin_path.py','cohort_engine.py','cohort_journal.py','scoped_cohort_journal.py','journal.py','reference_roster.py','dashboard_fixture.py','account.py','features.py','features4a.py','signals6a.py','regime.py','frozen.py','experts.py','economic.py','expanded4a.py','crossed.py','phase2.py','phase3more.py','entry3d.py','regime1e.py','early_models.py')
 paths=[*(HERE/n for n in names),ROOT/'MODEL_INVENTORY.json',ROOT/'space_budget.json'];return {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}
def plan(cid,roster):return {'cohort_id':cid,'roster':list(roster),'recipe_sha256':'0'*64,'verification_sha256':'1'*64,'initial_wealth':10000}
def main():
 before=source_hashes();models=load_candidate();ref=list(REFERENCE_SOURCE);policies=[x['key'] for x in json.loads((ROOT/'MODEL_INVENTORY.json').read_text())['labels']];first=ref+policies[:310];second=ref+policies[310:];mean,std=models.reference.head[42][:2]
 if len(set(policies))!=621 or len(first)+len(second)!=657:raise ValueError('synthetic cohort inventory')
 engine=CohortEngine(ReferenceRoster(models),mean,std);folder=ROOT/'tmp/synthetic'/('stress_cohorts_'+uuid.uuid4().hex);journal=ScopedCohortJournal(folder,{'scope':'synthetic_additive_load'},'synthetic');engine.arm('first',first);journal.record_arm(engine.snapshot(),plan('first',first));journal.start_session();slots=750001;start_ms=1672531200000;decisions=[];tick_ms=[];anomalies=[];arm_ms=None;begin=time.monotonic();viewer=None;viewer_log=None
 try:
  for i in range(slots):
   t=start_ms+100*i;v=1000000+round(6000*math.sin(i*2*math.pi/997));quote={'bid':dec(v),'bid_size':str(1+i%5),'ask':dec(v+200),'ask_size':str(1+(i//3)%5),'mid':dec(v+100),'exchange_ms':t,'receive_ms':t,'id':i};wall_start=time.time_ns();started=time.perf_counter_ns();wall=lambda:t+int((time.perf_counter_ns()-started)/1e6);action,events=engine.tick(t,quote,wall);flush=bool(action or events or t%500==0);snapshot=engine.snapshot() if flush else None;journal.record_cohort(t,quote,action,events,snapshot,flush);elapsed=(time.perf_counter_ns()-started)/1e6;tick_ms.append(elapsed)
   if elapsed>=100:anomalies.append({'slot_ms':t,'elapsed_ms':elapsed,'wall_start_ns':wall_start,'wall_end_ns':time.time_ns()})
   if action is not None:decisions.append({'slot_ms':t,'elapsed_ms':elapsed,'ready_ms':action['finished_ms']-t,'on_time':action['on_time'],'cohorts':len(action['prepared_entry_intents']),'enrolled':action['enrolled']})
   if i==0:
    viewer_log=(folder/'synthetic_dashboard.log').open('w');viewer=subprocess.Popen([sys.executable,'-I','-B',str(HERE/'dashboard_fixture.py'),str(folder),'--follow'],stdout=viewer_log,stderr=subprocess.STDOUT)
   if i==250000:
    started_arm=time.perf_counter_ns();journal.flush_cohort(engine.snapshot());old=engine.snapshot()['cohorts']['first'];engine.arm('second',second);journal.record_arm(engine.snapshot(),plan('second',second));arm_ms=(time.perf_counter_ns()-started_arm)/1e6
    if engine.snapshot()['cohorts']['first']!=old:raise ValueError('adding cohort changed existing state')
   if i and i%100000==0:
    if viewer.poll() is not None:raise ValueError('synthetic viewer exited')
    snapshot=engine.snapshot();journal.flush_cohort(snapshot);journal.end_session(True);journal.close();journal=ScopedCohortJournal(folder,{'scope':'synthetic_additive_load'},'synthetic')
    if journal.restored_cohorts!=snapshot:raise ValueError('cohort restart mismatch')
    engine=CohortEngine(ReferenceRoster(models),mean,std,restored=journal.restored_cohorts);journal.start_session()
   if i%10000==0:print(json.dumps({'stage':'synthetic_additive_load','slots':i+1,'total_slots':slots,'decisions':len(decisions),'active_cohorts':len(engine.cohorts),'elapsed_seconds':round(time.monotonic()-begin,1)}),flush=True)
  if viewer is None or viewer.poll() is not None:raise ValueError('synthetic viewer not running')
  journal.flush_cohort(engine.snapshot());journal.end_session(True)
 finally:
  journal.close()
  if viewer is not None:viewer.terminate();viewer.wait(timeout=5)
  if viewer_log is not None:viewer_log.close()
 check=ScopedCohortJournal(folder,{'scope':'synthetic_additive_load'},'synthetic')
 try:
  if check.restored_cohorts!=engine.snapshot() or check.db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('cohort final recovery')
  counts={k:check.db.execute('SELECT count(*) FROM '+k).fetchone()[0] for k in ('ticks','decisions','events','cohort_plans')}
 finally:check.close()
 if before!=source_hashes():raise ValueError('source changed during synthetic load')
 if counts['ticks']!=slots or counts['decisions']!=len(decisions) or len(decisions)<1000 or counts['cohort_plans']!=2 or len(engine.cohorts)!=2 or sum(len(c['accounts']) for c in engine.cohorts.values())!=657:raise ValueError('synthetic cohort counts')
 durations=np.asarray([x['elapsed_ms'] for x in decisions]);arr=np.asarray(tick_ms)
 if any(not x['on_time'] for x in decisions) or np.quantile(durations,.99)>=75 or np.max(durations)>=100 or arm_ms is None or arm_ms>=100:raise ValueError('synthetic deadline or additive enrollment delay')
 timing=folder/'timings.json';timing.write_text(json.dumps({'decisions':decisions,'tick_anomalies':anomalies,'arm_ms':arm_ms},sort_keys=True,allow_nan=False)+'\n');result={'status':'pass_synthetic_additive_cohort_load_only','scope':'synthetic_only','accounts':657,'cohorts':2,'decision_count':len(decisions),'decision_p99_ms':float(np.quantile(durations,.99)),'decision_max_ms':float(durations.max()),'tick_p99_ms':float(np.quantile(arr,.99)),'tick_over_100ms':len(anomalies),'arm_ms':arm_ms,'counts':counts,'timings_sha256':hashlib.sha256(timing.read_bytes()).hexdigest(),'source_sha256':before,'fixture':str(folder),'limitations':['Synthetic cohort journal only; the production writer, public feed and final acceptance remain unverified.','Guard-induced pauses and actual restart downtime must be reviewed separately.']};out=ROOT/'receipts/PARTIAL_ADDITIVE_LOAD.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({k:v for k,v in result.items() if k not in ('source_sha256','limitations')}),flush=True)
if __name__=='__main__':main()
