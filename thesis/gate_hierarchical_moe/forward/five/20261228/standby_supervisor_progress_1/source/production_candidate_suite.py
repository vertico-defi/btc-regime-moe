"""Run source-bound synthetic candidate checks; never touches a live account."""
import hashlib,json,os,subprocess,sys,time,uuid
from pathlib import Path
R=Path(__file__).resolve().parents[1];S=R/'src';tests=('test_production_journal.py','test_production_views.py','test_production_recovery.py','test_production_integration.py','test_standby_clock.py','test_standby_recorder.py','test_standby_worker.py','test_standby_readiness.py','test_standby_supervisor.py','test_handover_contract.py','test_legacy_boundary_check.py');sources=('production_journal.py','production_cohort_journal.py','production_views.py','production_cli.py','production_recovery.py','standby_clock.py','standby_recorder.py','standby_worker.py','standby_readiness.py','standby_entry.py','standby_supervisor.py','handover_contract.py','legacy_boundary_check.py',*tests)
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
before={x:sha(S/x) for x in sources};results=[]
for name in tests:
 p=subprocess.run([sys.executable,'-I','-B',str(S/name)],cwd=R,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
 if p.returncode:raise RuntimeError('synthetic test failed '+name+' '+p.stderr.decode(errors='replace')[-4000:])
 results.append({'test':name,'returncode':p.returncode,'stdout_sha256':hashlib.sha256(p.stdout).hexdigest(),'stderr_sha256':hashlib.sha256(p.stderr).hexdigest()});print(name+' passed',flush=True)
if before!={x:sha(S/x) for x in sources}:raise ValueError('candidate source changed during suite')
out={'status':'pass_synthetic_candidate_suite_only','source_sha256':before,'tests':results,'utc_ns':time.time_ns(),'limitations':['Synthetic fixtures only, not a production or handover authorization.','Live feed, pilot acceptance, publisher migration and real transition remain separately required.']};dest=R/('PRODUCTION_CANDIDATE_SUITE_'+uuid.uuid4().hex+'.json');fd=os.open(dest,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'w') as f:json.dump(out,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print('RECEIPT '+str(dest),flush=True)
