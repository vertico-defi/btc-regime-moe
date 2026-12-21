"""Package only small research artifacts and verify each member."""
from pathlib import Path
import hashlib,json,zipfile
P=Path(__file__).resolve().parent
files=[P/'PROTOCOL.md',P/'CONFIG_FROZEN.json',P/'GROUP_THRESHOLDS.json',P/'SPLITS.json',P/'REPORT.md',P/'results_section.tex',P/'study.py',P/'test_study.py',P/'independent_verify.py',P/'write_report.py',P/'run.log',P/'test.log']+sorted((P/'results').glob('*'))
items=[]
for p in files:
 assert p.is_file();b=p.read_bytes();items.append({'path':str(p.relative_to(P)),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
(P/'MANIFEST.json').write_text(json.dumps(items,indent=2));target=P/'phase1c_diagnostic_review.zip'
with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
 for p in files:z.write(p,str(p.relative_to(P)))
 z.write(P/'MANIFEST.json','MANIFEST.json')
with zipfile.ZipFile(target) as z:
 assert z.testzip() is None
 for item in items:
  data=z.read(item['path']);assert len(data)==item['bytes'] and hashlib.sha256(data).hexdigest()==item['sha256']
h=hashlib.sha256(target.read_bytes()).hexdigest();(P/'archive_sha256.txt').write_text(h+'  '+target.name+'\n');print('ARCHIVE_VERIFIED',target.resolve(),'bytes',target.stat().st_size,'sha256',h,'members',len(items)+1)
