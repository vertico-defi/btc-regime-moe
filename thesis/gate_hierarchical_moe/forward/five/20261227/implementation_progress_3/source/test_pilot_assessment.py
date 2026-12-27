"""Exercise the actual assessment entry point against an isolated fixture."""
import json,sqlite3,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;r=json.loads((ROOT/'five_realtime_receipt.json').read_text());folder=Path(r['folder'])
if r.get('status')!='pass_synthetic_realtime_only' or folder.parent!=ROOT/'tmp/synthetic' or folder.resolve()!=folder:raise ValueError('invalid synthetic fixture')
db=sqlite3.connect((folder/'paper.sqlite3').as_uri()+'?mode=ro',uri=True)
try:
 rows=db.execute('SELECT id FROM sessions WHERE clean=1').fetchall()
 if len(rows)!=1:raise ValueError('unexpected fixture sessions')
 sid=rows[0][0]
finally:db.close()
run=subprocess.run([sys.executable,'-I','-B',str(HERE/'assess_pilot_five.py'),str(folder),sid,'--synthetic'],cwd=ROOT,text=True,capture_output=True,timeout=120)
print(run.stdout,run.stderr,flush=True)
if run.returncode:raise SystemExit(run.returncode)
