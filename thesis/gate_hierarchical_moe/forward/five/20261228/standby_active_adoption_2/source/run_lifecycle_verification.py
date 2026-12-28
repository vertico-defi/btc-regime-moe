"""Run source-bound synthetic integration checks; never touches live services."""
import hashlib,json,os,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;PY=ROOT.parent/'macrohft_benchmark/.venv311/bin/python'
if Path(sys.executable).resolve()!=PY.resolve() or not sys.flags.isolated or not sys.flags.dont_write_bytecode:raise ValueError('verified isolated interpreter required')
names=('test_service_identity','test_handover_preflight','test_flock_ownership','test_lifecycle_bootstrap','test_cooperative_lease_fixture','test_successor_monitor','test_successor_heartbeat','test_active_worker','test_active_worker_adoption','test_active_adoption','test_standby_recorder','test_handover_controller_fixture','test_publisher_staging_fixture','test_publisher_staging_store_fixture','test_systemd_service_fixture','test_service_handover_integration','test_systemd_lock_race','test_connected_service_worker_fixture','test_service_adoption_integration')
sources=('active_worker.py','active_processor.py','production_journal.py','production_cohort_journal.py','production_recovery.py','cohort_engine.py','standby_clock.py','standby_recorder.py','successor_monitor.py','successor_heartbeat.py','lifecycle_provider_fixture.py','lifecycle_fixture_runner.py','cooperative_lease_fixture.py','ownership_lock_fixture.py','flock_ownership.py','service_identity.py','final_checkpoint_identity.py','legacy_boundary_check.py','handover_preflight.py','handover_controller_fixture.py','handover_journal.py','handover_decision.py','systemd_service_fixture.py','synthetic_lock_writer.py','publisher_staging_fixture.py','publisher_staging_store_fixture.py','publisher_v2_codec_fixture.py','publisher_migration_fixture.py',*(n+'.py' for n in names),'run_lifecycle_verification.py')
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
before={n:sha(HERE/n) for n in sources};code="import sys,unittest;sys.path.insert(0,sys.argv[1]);s=unittest.defaultTestLoader.loadTestsFromNames(sys.argv[2:]);r=unittest.TextTestRunner(verbosity=1).run(s);sys.exit(not r.wasSuccessful())"
p=subprocess.run([str(PY),'-I','-B','-c',code,str(HERE),*names],cwd=ROOT,stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=120)
if p.returncode:raise RuntimeError('synthetic suite failed: '+p.stderr[-5000:])
if before!={n:sha(HERE/n) for n in sources}:raise ValueError('source changed during synthetic suite')
out={'status':'pass_synthetic_lifecycle_and_publisher_recovery_only','source_sha256':before,'test_output':p.stderr,'utc_ns':time.time_ns(),'limitations':['No live retirement, production lifecycle attestation, publisher cutover or blockchain operation was tested.','Synthetic systemd tests controlled uniquely named fixture units only.']}
path=ROOT/('LIFECYCLE_SYNTHETIC_VERIFICATION_'+str(time.time_ns())+'.json');fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,'w') as f:json.dump(out,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
print(json.dumps({'status':out['status'],'receipt':str(path),'test_output':p.stderr.strip()}))
