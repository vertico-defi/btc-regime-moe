"""Synthetic independent verification of provisional report files."""
import csv,hashlib,io,json,subprocess,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import final_report_render as render,verify_final_report as verify
import final_coverage
import test_final_report_render as fixture
class Tests(unittest.TestCase):
 def prepare(self):
  root=fixture.Tests().prepare();out=root/'report';render.render(root,out,scope='synthetic');return root,out
 def test_independent_replay_and_rendered_inventory(self):
  root,out=self.prepare();result=verify.verify(root,out,scope='synthetic');self.assertEqual(result['status'],'partial_independent_report_checks_only');self.assertEqual(result['accounts'],18);self.assertEqual(result['groups'],6);self.assertEqual(result['daily_rows'],54)
 def test_hash_and_self_consistent_wrong_account_rejected(self):
  root,out=self.prepare();p=out/'accounts.csv';original=p.read_bytes();p.write_bytes(original+b'bad')
  with self.assertRaisesRegex(ValueError,'report file hash mismatch'):verify.verify(root,out,scope='synthetic')
  rows=list(csv.DictReader(io.StringIO(original.decode())));rows[0]['cash']='1';s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows);p.write_text(s.getvalue());manifest_path=out/'REPORT_MANIFEST.json';manifest=json.loads(manifest_path.read_text());manifest['files']['accounts.csv']=hashlib.sha256(p.read_bytes()).hexdigest();manifest_path.write_text(json.dumps(manifest))
  with self.assertRaisesRegex(ValueError,'account CSV mismatch'):verify.verify(root,out,scope='synthetic')
 def test_modified_daily_return_detected_after_rehash(self):
  root,out=self.prepare();p=out/'daily_returns.csv';rows=list(csv.DictReader(io.StringIO(p.read_text())));item=next(r for r in rows if r['status']=='valid');item['return']='0.2';s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows);p.write_text(s.getvalue());manifest_path=out/'REPORT_MANIFEST.json';manifest=json.loads(manifest_path.read_text());manifest['files']['daily_returns.csv']=hashlib.sha256(p.read_bytes()).hexdigest();manifest_path.write_text(json.dumps(manifest))
  with self.assertRaisesRegex(ValueError,'daily return mismatch'):verify.verify(root,out,scope='synthetic')
 def test_modified_pdf_sharpe_count_detected_after_rehash(self):
  root,out=self.prepare();section=out/'original18_section.tex';text=section.read_text();self.assertIn('-- (2)',text);section.write_text(text.replace('-- (2)','-- (9)',1))
  p=subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error','-no-shell-escape','-jobname=original18_report','original18_wrapper.tex'],cwd=out,capture_output=True,text=True,timeout=30);self.assertEqual(p.returncode,0,p.stdout[-1000:])
  manifest_path=out/'REPORT_MANIFEST.json';manifest=json.loads(manifest_path.read_text())
  for name in manifest['files']:manifest['files'][name]=hashlib.sha256((out/name).read_bytes()).hexdigest()
  manifest_path.write_text(json.dumps(manifest))
  with self.assertRaisesRegex(ValueError,'PDF account Sharpe mismatch'):verify.verify(root,out,scope='synthetic')
 def test_capture_manifest_change_invalidates_report_provenance(self):
  root,out=self.prepare();p=root/'MANIFEST.json';manifest=json.loads(p.read_bytes());manifest['additional_metadata']='changed';p.write_text(json.dumps(manifest))
  with self.assertRaisesRegex(ValueError,'report provenance binding differs'):verify.verify(root,out,scope='synthetic')
 def test_coverage_counts_render_and_recheck(self):
  root=fixture.Tests().prepare();snapshot_path=root/'final_snapshot.json';snap=json.loads(snapshot_path.read_bytes());snap['minute_metadata']=[{'t':0,'finished_ms':20,'on_time':True},{'t':60000,'finished_ms':60100,'on_time':False}];snap['session_metadata']=[{'t':0,'pid':1,'event':'start'},{'t':snap['checkpoint']['t']+100,'pid':1,'event':'stop'}];snap['coverage']=final_coverage.summarize(snap['checkpoint']['t'],snap['rows'],snap['minute_metadata'],snap['session_metadata'],snap['events'],snap['checkpoint']['missed']);raw=json.dumps(snap,sort_keys=True,separators=(',',':')).encode();snapshot_path.write_bytes(raw);coverage_path=root/'coverage.json';coverage_path.write_text(json.dumps(snap['coverage']));manifest={'status':'private_final_snapshot_partial_verification_only','files':{'final_snapshot.json':hashlib.sha256(raw).hexdigest(),'coverage.json':hashlib.sha256(coverage_path.read_bytes()).hexdigest()}};(root/'MANIFEST.json').write_text(json.dumps(manifest));out=root/'report';render.render(root,out,scope='synthetic');result=verify.verify(root,out,scope='synthetic');self.assertEqual(result['accounts'],18);self.assertIn('including 1 late or unavailable decisions',(out/'original18_section.tex').read_text())
if __name__=='__main__':unittest.main()
