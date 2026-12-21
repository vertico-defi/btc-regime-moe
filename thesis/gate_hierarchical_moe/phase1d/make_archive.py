"""Package and independently verify the small Phase 1D review."""
from pathlib import Path
import hashlib,json,zipfile
P=Path(__file__).resolve().parent
names=['PROTOCOL.md','CONFIG_FROZEN.json','PHASE1C_REFERENCE_CONFIG.json','PHASE1C_REFERENCE_SPLITS.json','PHASE1C_REFERENCE_THRESHOLDS.json','REPORT.md','REPRODUCE.md','results_section.tex','standalone.tex','standalone.pdf','study.py','models.py','test_models.py','boundary_checks.py','independent_verify.py','daily_sign_counts.py','write_report.py','make_archive.py','run.log','test.log','verification.log','daily_sign_counts.log','latex_compile.log','verification.json'];files=[P/n for n in names]+sorted(p for p in (P/'results').iterdir() if p.is_file());items=[]
for p in files:
 assert p.is_file();b=p.read_bytes();items.append({'path':str(p.relative_to(P)),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
(P/'MANIFEST.json').write_text(json.dumps(items,indent=2));target=P/'phase1d_diagnostic_review.zip'
with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
 for p in files:z.write(p,str(p.relative_to(P)))
 z.write(P/'MANIFEST.json','MANIFEST.json')
with zipfile.ZipFile(target) as z:
 assert z.testzip() is None
 for x in items:
  b=z.read(x['path']);assert len(b)==x['bytes'] and hashlib.sha256(b).hexdigest()==x['sha256']
h=hashlib.sha256(target.read_bytes()).hexdigest();(P/'archive_sha256.txt').write_text(h+'  '+target.name+'\n');print('ARCHIVE_VERIFIED',target.resolve(),'bytes',target.stat().st_size,'sha256',h,'members',len(items)+1)
