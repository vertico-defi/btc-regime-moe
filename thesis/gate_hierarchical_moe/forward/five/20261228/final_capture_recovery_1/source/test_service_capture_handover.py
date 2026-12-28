"""Connected handover rehearsal using a temporary service and synthetic data."""
import copy,hashlib,json,os,sqlite3,subprocess,sys,unittest,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import capture_final_snapshot as capture,final_report_render as render,verify_final_report as verify
from test_handover_controller_fixture import Backend
from test_final_snapshot_reconcile import encoded
from handover_controller_fixture import FixtureController
from ownership_lock_fixture import FixtureLock,ROOT
from original_writer_lease import OriginalWriterLease
from systemd_service_fixture import FixtureService

class Tests(unittest.TestCase):
 def exercise(self,fail):
  root=ROOT/'tmp/synthetic'/('capture_handover_'+uuid.uuid4().hex);root.mkdir(mode=0o700,parents=True);lockpath=root/'writer.lock';lockpath.write_text('synthetic only\n');service=FixtureService();service.create();legacy=ROOT.parent/'gate_moe_forward';sources=[legacy/x for x in ('statement.py','account.py','monitor.py')];source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources};statement=capture.load_verified_statement(legacy,source_hashes)
  signature={'schema':1,'mode':'PAPER','fees':0,'start':10000,'arms':['F','A','N','S','Aj','Nj'],'seeds':[42,43,44]};accounts={}
  for arm in signature['arms']:
   for seed in signature['seeds']:
    a=statement.Account();a.last_ms=2000;accounts[f'{arm}.{seed}']=a.to_dict()
  cp={'t':2000,'missed':0,'accounts':accounts};sigraw=encoded(signature).decode();cpraw=encoded(cp).decode();dbpath=root/'paper.sqlite3';db=sqlite3.connect(dbpath);db.executescript('CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT);CREATE TABLE grid(t INTEGER PRIMARY KEY,bid TEXT,ask TEXT);CREATE TABLE events(t INTEGER,account TEXT,data TEXT);CREATE TABLE minutes(t INTEGER PRIMARY KEY,data TEXT);CREATE TABLE sessions(t INTEGER,pid INTEGER,event TEXT);');db.executemany('INSERT INTO meta VALUES (?,?)',[('signature',sigraw),('checkpoint',cpraw)]);db.executemany('INSERT INTO grid VALUES (?,?,?)',[(1000,'1','2'),(2000,'1','2')]);db.executemany('INSERT INTO sessions VALUES (?,?,?)',[(900,1,'start'),(2100,1,'stop')]);db.commit();db.close()
  db=sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True);rows=capture.summarize_retained(statement,root,db);db.close();oldcp=copy.deepcopy(cp);oldcp['t']=1000;old={'kind':'interim_not_final','signature':signature,'checkpoint':oldcp,'events':[],'rows':rows,'source_code_sha256':source_hashes};oldraw=encoded(old);st=dbpath.stat();receipt={'status':'final_checkpoint_identity_only_not_retirement_proof','cutoff_ms':2000,'checkpoint_sha256':hashlib.sha256(cpraw.encode()).hexdigest(),'signature_sha256':hashlib.sha256(sigraw.encode()).hexdigest(),'source_sha256':source_hashes,'lease_owner_pid':os.getpid(),'journal_device':st.st_dev,'journal_inode':st.st_ino,'interim_binding':{'snapshot_sha256':hashlib.sha256(oldraw).hexdigest(),'cutoff_ms':1000}}
  def state():
   p=subprocess.run(['systemctl','--user','show',service.unit,'-p','LoadState','-p','ActiveState','-p','MainPID'],capture_output=True,text=True,timeout=5);d=dict(x.split('=',1) for x in p.stdout.splitlines() if '=' in x)
   if d.get('LoadState')=='not-found' or d.get('ActiveState')=='inactive':return {'service_state':'inactive','monitor_count':0}
   if d.get('ActiveState')=='active' and int(d.get('MainPID','0'))>0:return {'service_state':'active','monitor_count':1}
   raise ValueError('synthetic service state unconfirmed')
  class BackendWithCapture(Backend):
   def __init__(self):super().__init__(fail=fail);self.legacy=FixtureLock(lockpath);self.successor=None;self.captured=None
   def graceful_stop(self):
    service.stop();self.legacy.close();self.legacy=None
    if state()['service_state']!='inactive':raise ValueError('synthetic service remains active')
    super().graceful_stop()
   def verify_final(self):
    self.successor=OriginalWriterLease(lockpath,lambda:state()['service_state']=='inactive',lambda lease:lease.assert_owner() and state()['service_state']=='inactive')
    def observe():
     if state()['service_state']!='inactive' or not self.successor.assert_owner():raise ValueError('fixture retirement or lock lost')
     return {'status':'inactive_service_and_exclusive_lock_verified_only','owner_pid':os.getpid()}
    test_receipt=dict(receipt)
    if fail:test_receipt['checkpoint_sha256']='0'*64
    try:self.captured=capture._capture(dbpath,root/'capture',oldraw,encoded(test_receipt),observe,sources,lambda db:capture.summarize_retained(statement,root,db))
    except ValueError:
     if not fail:raise
    super().verify_final()
   def enroll(self):
    if self.captured is None or not self.successor.assert_owner() or state()['service_state']!='inactive':raise ValueError('fixture capture or ownership unconfirmed')
    super().enroll()
   def rollback(self):
    self.successor.close();self.successor=None;self.legacy=FixtureLock(lockpath);service.create();super().rollback()
  backend=BackendWithCapture();controller=FixtureController(root,backend)
  try:
   for _ in range(10):
    result=controller.step()
    if result['state']=='active' or backend.rollbacks:break
   if fail:
    self.assertEqual((backend.enrolls,backend.rollbacks),(0,1));self.assertEqual(state()['service_state'],'active');self.assertFalse((root/'capture').exists())
   else:
    self.assertEqual((backend.enrolls,backend.rollbacks),(1,0));self.assertTrue(backend.successor.assert_owner());self.assertEqual(state()['service_state'],'inactive')
    with self.assertRaises(BlockingIOError):FixtureLock(lockpath)
    report=render.render(root/'capture',root/'capture/report',scope='synthetic',interim_raw=oldraw,identity_raw=encoded(receipt));checked=verify.verify(root/'capture',root/'capture/report',scope='synthetic',interim_raw=oldraw,identity_raw=encoded(receipt));self.assertEqual(report['status'],'draft_requires_independent_acceptance');self.assertEqual(checked['accounts'],18)
  finally:
   controller.close()
   if backend.successor:backend.successor.close()
   if backend.legacy:backend.legacy.close()
   if service.created:service.stop()
 def test_service_capture_then_enrollment(self):self.exercise(False)
 def test_bad_checkpoint_rolls_back_without_enrollment(self):self.exercise(True)
if __name__=='__main__':unittest.main()
