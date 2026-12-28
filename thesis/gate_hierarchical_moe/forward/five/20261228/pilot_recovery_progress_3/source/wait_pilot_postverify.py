"""Wait for the existing pilot; run a read-only recovery audit, never launch it."""
import json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];state=ROOT/'pilot/supervisor.json'
while True:
 try:s=json.loads(state.read_text())
 except (OSError,ValueError):time.sleep(30);continue
 status=s.get('status')
 if status=='pilot_supervisor_stopped_for_review':raise RuntimeError('existing pilot requires review: '+str(s.get('reason')))
 if status=='pilot_reconstruction_complete_independent_oracle_and_production_pending':
  folder=Path(s['folder']).absolute()
  if folder.parent!=ROOT/'pilot' or folder.resolve()!=folder:raise ValueError('unsafe pilot folder')
  if (folder/'PILOT_RECOVERY_INDEPENDENT.json').exists():raise RuntimeError('independent pilot receipt already exists; preserve and inspect it')
  p=subprocess.run([sys.executable,'-I','-B',str(ROOT/'src/verify_pilot_recovery.py')],cwd=ROOT,stdin=subprocess.DEVNULL,check=False)
  if p.returncode:raise RuntimeError('independent pilot recovery audit failed')
  print('Pilot post-verification complete; production and publisher transition remain separately gated.',flush=True);break
 time.sleep(30)
