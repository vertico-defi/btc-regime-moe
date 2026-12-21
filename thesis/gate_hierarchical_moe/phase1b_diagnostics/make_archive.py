"""Create and verify compact diagnostics ZIP without overwriting."""
from pathlib import Path
import hashlib,json,zipfile,os
P=Path(__file__).resolve().parent;target=P/'phase1b_diagnostics_small_v2.zip';files=[]
for p in sorted(P.rglob('*')):
 if not p.is_file() or p.is_symlink():continue
 rel=p.relative_to(P)
 if rel.parts[0]=='results' or (len(rel.parts)==1 and (p.suffix in ('.md','.py') or p.name=='audit_checks.json')):files.append(p)
assert not target.exists(),'Refusing to overwrite an existing archive'
manifest=[]
with zipfile.ZipFile(target,'x',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
 for p in files:
  rel=str(p.relative_to(P));data=p.read_bytes();manifest.append({'path':rel,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()});z.writestr(rel,data)
 z.writestr('MANIFEST.json',json.dumps(manifest,indent=2))
with zipfile.ZipFile(target) as z:
 assert z.testzip() is None
 for item in manifest:
  data=z.read(item['path']);assert len(data)==item['bytes'] and hashlib.sha256(data).hexdigest()==item['sha256']
assert target.stat().st_size<10*1024*1024
h=hashlib.sha256(target.read_bytes()).hexdigest();print('ARCHIVE_VERIFIED',target,'bytes',target.stat().st_size,'sha256',h,'members',len(manifest),flush=True)
