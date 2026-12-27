"""Guarded synthetic load of the compact cohort journal; never a live pilot."""
import hashlib,json,math,os,shutil,subprocess,sys,time,uuid,zlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;sys.path.insert(0,str(HERE))
from cohort_engine import CohortEngine
from cohort_journal import account_id
from compact_recovery_fixture import CompactFixture,encode
import compact_recovery_fixture as compact_module
from storage_codec_fast import pack_decision_raw_fast
compact_module.pack_decision_raw=pack_decision_raw_fast
from reference_roster import ReferenceRoster,REFERENCE_SOURCE
from storage_codec import unpack_market,unpack_event,unpack_decision
from thin_path import load_candidate
from storage_monitor import protected_reserve

def dec(v):return f'{v//10000}.{v%10000:04d}'
def source_hashes():
 names=('compact_fast_driver.py','compact_load_viewer.py','compact_recovery_fixture.py','storage_codec.py','storage_codec_fast.py','storage_monitor.py','guarded_metadata_test_v2.py','guard4b.py','thin_path.py','cohort_engine.py','cohort_journal.py','journal.py','reference_roster.py','account.py','features.py','features4a.py','signals6a.py','regime.py','frozen.py','experts.py','economic.py','expanded4a.py','crossed.py','phase2.py','phase3more.py','entry3d.py','regime1e.py','early_models.py')
 return {str((HERE/n).relative_to(ROOT)):hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in names}
def main():
 if shutil.disk_usage(ROOT).free-protected_reserve()<512*1024**2:raise ValueError('insufficient protected synthetic benchmark budget')
 before=source_hashes();candidate=load_candidate();models=ReferenceRoster(candidate);policies=[x['key'] for x in json.loads((ROOT/'MODEL_INVENTORY.json').read_text())['labels']];roster=list(REFERENCE_SOURCE)+policies
 if len(roster)!=639 or len(set(roster))!=639:raise ValueError('synthetic roster mismatch')
 mean,std=candidate.reference.head[42][:2];e=CohortEngine(models,mean,std);e.arm('fixture',roster);folder=ROOT/'tmp/synthetic'/('compact_fast_load_'+uuid.uuid4().hex);j=CompactFixture(folder,roster,initial=e.snapshot());slots=750001;start=1672531200000;duration=[];decision_times=[];tick_anomalies=[];market_hash=hashlib.sha256();event_hash=hashlib.sha256();decision_hash=hashlib.sha256();peak_wal=peak_db=0;viewer=viewer_log=None;began=time.monotonic();restarts=0
 try:
  for i in range(slots):
   t=start+100*i;v=1000000+round(6000*math.sin(i*2*math.pi/997));q={'bid':dec(v),'bid_size':str(1+i%5),'ask':dec(v+200),'ask_size':str(1+(i//3)%5),'mid':dec(v+100),'exchange_ms':t,'receive_ms':t,'id':i};wall_start=time.time_ns();stamp=time.perf_counter_ns();wall=lambda:t+int((time.perf_counter_ns()-stamp)/1e6);action,events=e.tick(t,q,wall);after_engine=time.perf_counter_ns();snapshot=e.snapshot() if t%60000==59900 or t%86400000==0 else None;seal=j.open_count+1>=1000;commit=j.pending_since_commit+1>=5;j.record(t,q,action,events,snapshot);end_tick=time.perf_counter_ns();elapsed=(end_tick-stamp)/1e6
   market_hash.update(encode([t,t,t,str(i),q['bid'],q['bid_size'],q['ask'],q['ask_size']])+b'\n')
   if action is not None:
    if not action['on_time']:raise ValueError('synthetic decision missed')
    duration.append(elapsed);decision_times.append(t);decision_hash.update(str(t).encode()+b'\n'+encode(action)+b'\n')
   ordered=[];ordinal={}
   for event in events:
    item=dict(event);key=account_id(item['cohort'],item['account']);policy=item['account'];item['account']=key;item['policy']=policy;n=ordinal.get(key,0);ordinal[key]=n+1;ordered.append((key,n,item))
   for key,n,item in sorted(ordered,key=lambda x:(x[0],x[1])):event_hash.update(encode([t,key,n])+b'\n'+encode(item)+b'\n')
   if elapsed>=100:tick_anomalies.append({'slot_index':i,'elapsed_ms':elapsed,'engine_ms':(after_engine-stamp)/1e6,'snapshot_and_storage_ms':(end_tick-after_engine)/1e6,'decision':action is not None,'events':len(events),'segment_seal':seal,'full_checkpoint':snapshot is not None,'transaction_commit':commit,'wall_start_ns':wall_start,'wall_end_ns':time.time_ns()})
   if i==0:
    viewer_log=(folder/'synthetic_viewer.log').open('w');viewer=subprocess.Popen([sys.executable,'-I','-B',str(HERE/'compact_load_viewer.py'),str(folder)],stdout=viewer_log,stderr=subprocess.STDOUT)
   if i and i%100000==0:
    if viewer.poll() is not None:raise ValueError('synthetic viewer stopped')
    expected=e.snapshot();j.flush();j.close();j=CompactFixture(folder,roster);restored=j.recover()
    if encode(restored)!=encode(expected):raise ValueError('synthetic compact restart state mismatch')
    e=CohortEngine(models,mean,std,restored=restored);restarts+=1
   if i%5000==0:
    path=folder/'compact.sqlite3';wal=Path(str(path)+'-wal');peak_db=max(peak_db,path.stat().st_size);peak_wal=max(peak_wal,wal.stat().st_size if wal.exists() else 0)
   if i%10000==0:print(json.dumps({'stage':'synthetic_compact_load','slots':i+1,'total_slots':slots,'decisions':len(duration),'restarts':restarts,'elapsed_seconds':round(time.monotonic()-began,1)}),flush=True)
  if viewer is None or viewer.poll() is not None:raise ValueError('synthetic viewer not running')
  j.flush();expected=e.snapshot()
  if encode(j.recover())!=encode(expected) or j.db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('synthetic compact final recovery')
  mh=hashlib.sha256();tick_count=0
  for first,last,n,payload in j.db.execute('SELECT start_t,end_t,n,payload FROM market_segments ORDER BY start_t'):
   rows=unpack_market(payload)
   if len(rows)!=n or rows[0][0]!=first or rows[-1][0]!=last:raise ValueError('market segment boundaries')
   for row in rows:mh.update(encode(row)+b'\n');tick_count+=1
  for row in j.db.execute('SELECT * FROM open_ticks ORDER BY t'):mh.update(encode(tuple(row))+b'\n');tick_count+=1
  eh=hashlib.sha256();event_count=0
  for t,key,n,payload in j.db.execute('SELECT e.t,a.identity,e.ordinal,e.payload FROM events e JOIN accounts a ON a.id=e.account_id ORDER BY e.t,a.identity,e.ordinal'):
   eh.update(encode([t,key,n])+b'\n'+unpack_event(payload,key)+b'\n');event_count+=1
  dh=hashlib.sha256();decision_count=0
  for t,payload in j.db.execute('SELECT t,payload FROM decisions ORDER BY t'):dh.update(str(t).encode()+b'\n'+unpack_decision(payload,j.names)+b'\n');decision_count+=1
  if tick_count!=slots or mh.digest()!=market_hash.digest() or eh.digest()!=event_hash.digest() or dh.digest()!=decision_hash.digest() or decision_count!=len(duration) or restarts!=7 or source_hashes()!=before:raise ValueError('synthetic compact reconstruction or provenance mismatch')
 finally:
  j.close()
  if viewer is not None:viewer.terminate();viewer.wait(timeout=5)
  if viewer_log is not None:viewer_log.close()
 if len(duration)<1000 or np.quantile(duration,.99)>=75 or max(duration)>=100:raise ValueError('synthetic compact decision deadline')
 timing=folder/'timings.json';fd=os.open(timing,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'wb') as f:f.write(encode({'decisions':list(zip(decision_times,duration)),'tick_anomalies':tick_anomalies}));f.flush();os.fsync(f.fileno())
 result={'status':'pass_synthetic_compact_fast_load_only','scope':'synthetic_only','accounts':639,'slots':slots,'decision_count':len(duration),'decision_p99_ms':float(np.quantile(duration,.99)),'decision_max_ms':max(duration),'tick_over_100ms':len(tick_anomalies),'tick_anomalies':tick_anomalies,'timings_sha256':hashlib.sha256(timing.read_bytes()).hexdigest(),'event_count':event_count,'restarts':restarts,'market_sha256':market_hash.hexdigest(),'event_sha256':event_hash.hexdigest(),'decision_sha256':decision_hash.hexdigest(),'final_state_sha256':hashlib.sha256(encode(expected)).hexdigest(),'database_bytes':(folder/'compact.sqlite3').stat().st_size,'peak_db_sampled_bytes':peak_db,'peak_wal_sampled_bytes':peak_wal,'elapsed_seconds':time.monotonic()-began,'source_sha256':before,'output':str(folder),'limitations':['Synthetic one-cohort prototype only; not a public feed, live service, production dashboard, or dynamic-enrollment acceptance.','Clock restarts require a fresh feature warm-up; tick delays need separate review.','Daily marks, many-cohort additions and complete production integration require further verification.']};out=ROOT/'receipts/SYNTHETIC_COMPACT_FAST_LOAD.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({k:v for k,v in result.items() if k not in ('source_sha256','tick_anomalies','limitations')},sort_keys=True),flush=True)
if __name__=='__main__':main()
