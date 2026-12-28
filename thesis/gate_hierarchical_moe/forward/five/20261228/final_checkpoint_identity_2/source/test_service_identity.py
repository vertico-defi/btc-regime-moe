"""Exercise the shared read-only identity observer on a real fixture unit."""
import hashlib,json,sqlite3,subprocess,sys,time,unittest,uuid
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import service_identity as identity
import final_checkpoint_identity as final_identity
from systemd_service_fixture import FixtureService
from ownership_lock_fixture import FixtureLock,ROOT
from cooperative_lease_fixture import Lease
HERE=Path(__file__).resolve().parent

class Tests(unittest.TestCase):
 def test_final_identity_capture_after_fixture_stop(self):
  folder=ROOT/'tmp/synthetic'/('final_identity_'+uuid.uuid4().hex);folder.mkdir(mode=0o700,parents=True)
  lock=folder/'writer.lock';lock.write_text('synthetic only\n');service=FixtureService();lease=None
  try:
   service.create();service.stop();lease=Lease(lock,lambda:True,lambda:{'service_state':'inactive','monitor_count':0})
   dbpath=folder/'paper.sqlite3';db=sqlite3.connect(dbpath)
   try:
    db.executescript('CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT);CREATE TABLE grid(t INTEGER PRIMARY KEY);')
    signature={'schema':1,'mode':'PAPER','fees':0,'arms':['F','A','N','S','Aj','Nj'],'seeds':[42,43,44]}
    accounts={f'{a}.{s}':{'position':0,'pending_side':0,'pending_reason':None,'halted':False,'last_ms':60000} for a in signature['arms'] for s in signature['seeds']}
    checkpoint={'t':60000,'accounts':accounts}
    db.executemany('INSERT INTO meta VALUES (?,?)',[('signature',json.dumps(signature)),('checkpoint',json.dumps(checkpoint))]);db.execute('INSERT INTO grid VALUES (60000)');db.commit()
    source=folder/'synthetic_source.py';source.write_text('# synthetic source\n');dest=folder/'final_identity.json'
    observe=lambda:identity.observe_retired(service.unit,folder,('synthetic_missing_writer.py',str(folder)),lease,require_disabled=False)
    expected_sources={source.name:hashlib.sha256(source.read_bytes()).hexdigest()}
    result=final_identity._capture(dbpath,dest,60000,observe,[source],expected_signature=signature,expected_sources=expected_sources)
    self.assertEqual(result['status'],'final_checkpoint_identity_only_not_retirement_proof');self.assertEqual(result['accounts'],18);self.assertEqual(result['exposed_accounts'],0)
    with self.assertRaisesRegex(ValueError,'existing receipt'):final_identity._capture(dbpath,dest,60000,observe,[source])
    with self.assertRaisesRegex(ValueError,'signature differs'):final_identity._capture(dbpath,folder/'wrong_signature.json',60000,observe,[source],expected_signature={})
    with self.assertRaisesRegex(ValueError,'source differs'):final_identity._capture(dbpath,folder/'wrong_source.json',60000,observe,[source],expected_sources={})
    checkpoint['accounts']['F.42']['position']=1;db.execute('UPDATE meta SET v=? WHERE k=?',(json.dumps(checkpoint),'checkpoint'));db.commit();bad=folder/'should_not_exist.json'
    with self.assertRaisesRegex(ValueError,'not flat'):final_identity._capture(dbpath,bad,60000,observe,[source])
    self.assertFalse(bad.exists())
   finally:db.close()
  finally:
   if lease:lease.close()
   if service.created:service.stop()
 def test_interim_evidence_hash_binding(self):
  base=ROOT/'tmp/synthetic'/('interim_identity_'+uuid.uuid4().hex);base.mkdir(mode=0o700,parents=True);folder=base/'interim';folder.mkdir()
  snap=folder/'committed_snapshot.json';snap.write_text(json.dumps({'kind':'interim_not_final','signature':{'mode':'PAPER'},'source_code_sha256':{'account.py':'a'*64},'checkpoint':{'t':60000}}))
  manifest=folder/'V2_MANIFEST.json';manifest.write_text(json.dumps({snap.name:hashlib.sha256(snap.read_bytes()).hexdigest()}))
  verification={'status':'pass_interim_v2_with_disclosed_drawdown_limit','accounts':18,'manifest_sha256':hashlib.sha256(manifest.read_bytes()).hexdigest(),'snapshot_sha256':hashlib.sha256(snap.read_bytes()).hexdigest()}
  (folder/'INTERIM_V2_VERIFICATION.json').write_text(json.dumps(verification))
  result=final_identity.verified_interim(base,folder);self.assertEqual(result['cutoff_ms'],60000)
  manifest.write_text(json.dumps({snap.name:'0'*64}));verification['manifest_sha256']=hashlib.sha256(manifest.read_bytes()).hexdigest();(folder/'INTERIM_V2_VERIFICATION.json').write_text(json.dumps(verification))
  with self.assertRaisesRegex(ValueError,'hash mismatch'):final_identity.verified_interim(base,folder)
 def test_real_fixture_writer_identity_lock_and_races(self):
  folder=ROOT/'tmp/synthetic'/('identity_'+uuid.uuid4().hex);folder.mkdir(mode=0o700,parents=True)
  lock=folder/'writer.lock';lock.write_text('synthetic only\n');events=folder/'writer_events.jsonl';service=FixtureService()
  try:
   p=subprocess.run(['systemd-run','--user','--quiet','--unit',service.unit,'--description',service.description,'--property=Restart=no','--property=Nice=15','--property=IOSchedulingClass=idle','--property=RuntimeMaxSec=60','--working-directory='+str(folder),sys.executable,'-I','-B',str(HERE/'synthetic_lock_writer.py'),str(folder)],capture_output=True,text=True,timeout=10)
   if p.returncode:raise RuntimeError('fixture service launch failed: '+p.stderr[-300:])
   service.created=True
   for _ in range(100):
    rows=[json.loads(line) for line in events.read_text().splitlines()] if events.exists() else []
    if rows:break
    time.sleep(.05)
   self.assertEqual(rows[-1]['status'],'acquired')
   args=(str(HERE/'synthetic_lock_writer.py'),str(folder))
   result=identity.observe(service.unit,folder,args,lock)
   self.assertEqual(result['pid'],rows[-1]['pid']);self.assertTrue(result['lock_owner_verified'])
   with self.assertRaisesRegex(ValueError,'process identity'):identity.observe(service.unit,folder,('not-the-writer',),lock)
   other=folder/'unheld.lock';other.write_text('synthetic only\n')
   with self.assertRaisesRegex(ValueError,'writer lock'):identity.observe(service.unit,folder,args,other)
   real=identity.unit_state;calls=[]
   def changed(unit):
    data=real(unit);calls.append(True)
    if len(calls)>1:data['ExecMainStartTimestampMonotonic']='0'
    return data
   with patch.object(identity,'unit_state',side_effect=changed):
    with self.assertRaisesRegex(ValueError,'changed during observation'):identity.observe(service.unit,folder,args,lock)
   separate=folder/'other';separate.mkdir();(separate/'writer.lock').write_text('synthetic only\n');lease=FixtureLock(separate/'writer.lock')
   try:
    with self.assertRaisesRegex(ValueError,'not confirmed inactive'):identity.observe_retired(service.unit,folder,args,lease,require_disabled=False)
   finally:lease.close()
   service.stop()
   with self.assertRaises((ValueError,RuntimeError)):identity.observe(service.unit,folder,args,lock)
   lease=Lease(lock,lambda:True,lambda:{'service_state':'inactive','monitor_count':0})
   try:
    retired=identity.observe_retired(service.unit,folder,args,lease,require_disabled=False)
    self.assertEqual(retired['status'],'inactive_service_and_exclusive_lock_verified_only')
    with self.assertRaisesRegex(ValueError,'autostart'):identity.observe_retired(service.unit,folder,args,lease,require_disabled=True)
    contender=FixtureService()
    try:
     run=subprocess.run(['systemd-run','--user','--quiet','--unit',contender.unit,'--description',contender.description,'--property=Restart=no','--property=Nice=15','--property=IOSchedulingClass=idle','--property=RuntimeMaxSec=60','--working-directory='+str(folder),sys.executable,'-I','-B','-c','import time;time.sleep(30)',*args],capture_output=True,text=True,timeout=10)
     if run.returncode:raise RuntimeError('fixture contender launch failed: '+run.stderr[-300:])
     contender.created=True
     for _ in range(100):
      if identity.matching_writers(folder,args):break
      time.sleep(.05)
     self.assertTrue(identity.matching_writers(folder,args))
     with self.assertRaisesRegex(ValueError,'unexpected original writer'):identity.observe_retired(service.unit,folder,args,lease,require_disabled=False)
    finally:
     if contender.created:contender.stop()
    service.create()
    with self.assertRaisesRegex(ValueError,'not confirmed inactive'):identity.observe_retired(service.unit,folder,args,lease,require_disabled=False)
    service.stop()
    lease.close()
    with self.assertRaisesRegex(ValueError,'lease is not confirmed'):identity.observe_retired(service.unit,folder,args,lease,require_disabled=False)
   finally:
    if not lease.file.closed:lease.close()
  finally:
   if service.created:service.stop()

if __name__=='__main__':unittest.main()
