from pathlib import Path
import json,hashlib
P=Path(__file__).resolve().parent
for name,expected in json.loads((P/'RUN_MANIFEST.json').read_text())['files'].items():
 h=hashlib.sha256()
 with (P/name).open('rb') as f:
  for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
 if h.hexdigest()!=expected:raise RuntimeError('frozen hash mismatch '+name)
print('MANIFEST_VERIFIED',flush=True)
