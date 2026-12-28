"""Synthetic retirement-gated final capture and reconciliation checks."""
import copy,hashlib,json,os,sqlite3,sys,unittest,uuid
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import capture_final_snapshot as c
from test_final_snapshot_reconcile import fixture,encoded
ROOT=HERE.parent/'tmp/synthetic'
class Tests(unittest.TestCase):
 def prepare(self):
  root=ROOT/('final_capture_'+uuid.uuid4().hex);root.mkdir(mode=0o700,parents=True);source=root/'account.py';source.write_text('# synthetic source\n');sources={'account.py':hashlib.sha256(source.read_bytes()).hexdigest()}
  old,final,receipt=fixture();old['source_code_sha256']=sources;final['source_code_sha256']=sources;receipt['source_sha256']=sources
  for row in old['rows']+final['rows']:row['first_decision_utc']=None
  checkpoint=encoded(final['checkpoint']).decode();signature=encoded(final['signature']).decode();receipt.update(checkpoint_sha256=hashlib.sha256(checkpoint.encode()).hexdigest(),signature_sha256=hashlib.sha256(signature.encode()).hexdigest(),lease_owner_pid=os.getpid());receipt['interim_binding']['snapshot_sha256']=hashlib.sha256(encoded(old)).hexdigest()
  dbpath=root/'paper.sqlite3';db=sqlite3.connect(dbpath);db.executescript('CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT);CREATE TABLE grid(t INTEGER PRIMARY KEY,bid TEXT,ask TEXT);CREATE TABLE events(t INTEGER,account TEXT,data TEXT);CREATE TABLE minutes(t INTEGER PRIMARY KEY,data TEXT);CREATE TABLE sessions(t INTEGER,pid INTEGER,event TEXT);');db.executemany('INSERT INTO meta VALUES (?,?)',[('signature',signature),('checkpoint',checkpoint)]);db.executemany('INSERT INTO grid VALUES (?,?,?)',[(1000,'1','2'),(2000,'1','2')]);db.executemany('INSERT INTO sessions VALUES (?,?,?)',[(900,1,'start'),(2100,1,'stop')]);db.commit();db.close()
  receipt.update(journal_device=dbpath.stat().st_dev,journal_inode=dbpath.stat().st_ino)
  observer=lambda:{'status':'inactive_service_and_exclusive_lock_verified_only','owner_pid':os.getpid()}
  def summary(db):db.execute('BEGIN');db.execute('SELECT count(*) FROM grid').fetchone();return copy.deepcopy(final['rows'])
  return root,dbpath,source,old,receipt,observer,summary
 def test_capture_is_private_partial_and_bound(self):
  root,db,source,old,receipt,observe,summary=self.prepare();out=root/'result';v=c._capture(db,out,encoded(old),encoded(receipt),observe,[source],summary);self.assertEqual(v['status'],'private_final_snapshot_partial_verification_only');self.assertEqual(v['accounts'],18);manifest=json.loads((out/'MANIFEST.json').read_text());self.assertEqual(manifest['files']['final_snapshot.json'],hashlib.sha256((out/'final_snapshot.json').read_bytes()).hexdigest());self.assertEqual(json.loads((out/'partial_reconciliation.json').read_text())['status'],'partial_snapshot_reconciliation_only')
  recovered=c.verify_existing(out,encoded(old),encoded(receipt));self.assertEqual(recovered['status'],'partial_capture_integrity_only');self.assertEqual(recovered['accounts'],18)
  with self.assertRaisesRegex(ValueError,'existing destination'):c._capture(db,out,encoded(old),encoded(receipt),observe,[source],summary)
 def test_interrupted_or_tampered_capture_is_preserved_and_rejected(self):
  root,db,source,old,receipt,observe,summary=self.prepare();partial=root/'partial';partial.mkdir(mode=0o700);(partial/'final_snapshot.json').write_text('{}')
  with self.assertRaisesRegex(ValueError,'incomplete or unsafe capture'):c.verify_existing(partial,encoded(old),encoded(receipt))
  self.assertTrue((partial/'final_snapshot.json').is_file());out=root/'result';c._capture(db,out,encoded(old),encoded(receipt),observe,[source],summary);p=out/'coverage.json';p.write_text('{}')
  with self.assertRaisesRegex(ValueError,'capture file hash differs'):c.verify_existing(out,encoded(old),encoded(receipt))
  self.assertTrue(p.is_file())
 def test_no_retirement_or_checkpoint_tamper_no_output(self):
  root,db,source,old,receipt,observe,summary=self.prepare();out=root/'result'
  with self.assertRaisesRegex(ValueError,'retirement'):c._capture(db,out,encoded(old),encoded(receipt),lambda:{'status':'active'},[source],summary)
  self.assertFalse(out.exists());receipt['checkpoint_sha256']='0'*64
  with self.assertRaisesRegex(ValueError,'checkpoint or signature hash'):c._capture(db,out,encoded(old),encoded(receipt),observe,[source],summary)
  self.assertFalse(out.exists())
  receipt['journal_inode']+=1
  with self.assertRaisesRegex(ValueError,'unbound journal identity'):c._capture(db,out,encoded(old),encoded(receipt),observe,[source],summary)
  self.assertFalse(out.exists())
 def test_changed_lease_prevents_output(self):
  root,db,source,old,receipt,observe,summary=self.prepare();out=root/'result';calls=iter([observe(),{'status':'inactive_service_and_exclusive_lock_verified_only','owner_pid':os.getpid()+1}])
  with self.assertRaisesRegex(ValueError,'service, lease or journal'):c._capture(db,out,encoded(old),encoded(receipt),lambda:next(calls),[source],summary)
  self.assertFalse(out.exists())
 def test_missing_final_stop_prevents_capture(self):
  root,dbpath,source,old,receipt,observe,summary=self.prepare();out=root/'result';db=sqlite3.connect(dbpath)
  try:db.execute("DELETE FROM sessions WHERE event='stop'");db.commit()
  finally:db.close()
  with self.assertRaisesRegex(ValueError,'clean final session stop'):c._capture(dbpath,out,encoded(old),encoded(receipt),observe,[source],summary)
  self.assertFalse(out.exists())
class RealStatementAdapterTests(unittest.TestCase):
 def test_modified_source_identity_is_rejected(self):
  legacy=HERE.parent.parent/'gate_moe_forward';sources={x:'0'*64 for x in ('statement.py','account.py','monitor.py')}
  with self.assertRaisesRegex(ValueError,'source identity'):c.load_verified_statement(legacy,sources)
 def test_actual_statement_on_synthetic_journal(self):
  import types
  legacy=HERE.parent.parent/'gate_moe_forward';source_paths=[legacy/x for x in ('statement.py','account.py','monitor.py')];sources={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths};prior_account=sys.modules.get('account');statement=c.load_verified_statement(legacy,sources);account=types.SimpleNamespace(Account=statement.Account)
  try:
   root=ROOT/('final_statement_'+uuid.uuid4().hex);root.mkdir(mode=0o700,parents=True);dbpath=root/'paper.sqlite3';signature={'schema':1,'mode':'PAPER','fees':0,'start':10000,'arms':['F','A','N','S','Aj','Nj'],'seeds':[42,43,44]};states={}
   for arm in signature['arms']:
    for seed in signature['seeds']:
     a=account.Account();a.last_ms=2000;states[f'{arm}.{seed}']=a.to_dict()
   checkpoint={'t':2000,'missed':0,'accounts':states};sigraw=encoded(signature).decode();cpraw=encoded(checkpoint).decode();db=sqlite3.connect(dbpath);db.executescript('CREATE TABLE meta(k TEXT PRIMARY KEY,v TEXT);CREATE TABLE grid(t INTEGER PRIMARY KEY,bid TEXT,ask TEXT);CREATE TABLE events(t INTEGER,account TEXT,data TEXT);CREATE TABLE minutes(t INTEGER PRIMARY KEY,data TEXT);CREATE TABLE sessions(t INTEGER,pid INTEGER,event TEXT);');db.executemany('INSERT INTO meta VALUES (?,?)',[('signature',sigraw),('checkpoint',cpraw)]);db.executemany('INSERT INTO grid VALUES (?,?,?)',[(1000,'1','2'),(2000,'1','2')]);db.executemany('INSERT INTO sessions VALUES (?,?,?)',[(900,1,'start'),(2100,1,'stop')]);db.commit();db.close()
   connection=sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True);rows=c.summarize_retained(statement,root,connection);self.assertTrue(connection.in_transaction);connection.close()
   old_checkpoint=copy.deepcopy(checkpoint);old_checkpoint['t']=1000;old={'kind':'interim_not_final','signature':signature,'checkpoint':old_checkpoint,'events':[],'rows':rows,'source_code_sha256':sources};oldraw=encoded(old);receipt={'status':'final_checkpoint_identity_only_not_retirement_proof','cutoff_ms':2000,'checkpoint_sha256':hashlib.sha256(cpraw.encode()).hexdigest(),'signature_sha256':hashlib.sha256(sigraw.encode()).hexdigest(),'source_sha256':sources,'lease_owner_pid':os.getpid(),'interim_binding':{'snapshot_sha256':hashlib.sha256(oldraw).hexdigest(),'cutoff_ms':1000}}
   receipt.update(journal_device=dbpath.stat().st_dev,journal_inode=dbpath.stat().st_ino);observe=lambda:{'status':'inactive_service_and_exclusive_lock_verified_only','owner_pid':os.getpid()};v=c._capture(dbpath,root/'result',oldraw,encoded(receipt),observe,source_paths,lambda db:c.summarize_retained(statement,root,db));self.assertEqual(v['accounts'],18);self.assertEqual(v['status'],'private_final_snapshot_partial_verification_only');self.assertIs(statement.sqlite3,sqlite3)
   import final_report_metrics
   metrics=final_report_metrics.analyze((root/'result/final_snapshot.json').read_bytes(),(root/'result/MANIFEST.json').read_bytes());self.assertEqual(metrics['status'],'partial_final_metrics_only');self.assertEqual(len(metrics['groups']),6)
   import final_report_render
   report=final_report_render.render(root/'result',root/'result/report',scope='synthetic',interim_raw=oldraw,identity_raw=encoded(receipt));self.assertEqual(report['status'],'draft_requires_independent_acceptance');self.assertEqual(report['accounts'],18)
   import verify_final_report
   checked=verify_final_report.verify(root/'result',root/'result/report',scope='synthetic',interim_raw=oldraw,identity_raw=encoded(receipt));self.assertEqual(checked['status'],'partial_independent_report_checks_only');self.assertEqual(checked['accounts'],18)
  finally:self.assertIs(sys.modules.get('account'),prior_account)

if __name__=='__main__':unittest.main()
