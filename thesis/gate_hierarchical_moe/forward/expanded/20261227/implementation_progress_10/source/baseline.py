"""Capture only permitted legacy operational metadata and disk headroom."""
import json,os,shutil,subprocess,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];LIVE=ROOT.parent/'gate_moe_forward';PANEL=LIVE/'paper_state/panel.json';GIB=1024**3

def main():
 p=subprocess.run(['systemctl','--user','show','gate-moe-paper.service','-p','ActiveState','-p','SubState','-p','MainPID','-p','ExecMainStartTimestamp'],capture_output=True,text=True,timeout=5)
 if p.returncode:raise RuntimeError('cannot confirm service metadata')
 svc=dict(line.split('=',1) for line in p.stdout.splitlines() if '=' in line);panel=json.loads(PANEL.read_text());allowed=('status','t','received','reconnects','missed','rejected','streak','decision_ms');operational={k:panel.get(k) for k in allowed};st=PANEL.stat();db=(LIVE/'paper_state/paper.sqlite3').stat();mem={}
 for line in Path('/proc/meminfo').read_text().splitlines():
  k,_,v=line.partition(':')
  if k in ('MemAvailable','SwapTotal','SwapFree'):mem[k]=int(v.split()[0])*1024
 free=shutil.disk_usage(ROOT).free;floor=20*GIB
 result={'schema':'expansion-legacy-baseline-v1','utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'legacy_service':svc,'panel_operational_fields':operational,'panel_age_s':round(time.time()-st.st_mtime,3),'legacy_db_stat_only':{'bytes':db.st_size,'mtime_ns':db.st_mtime_ns},'free_bytes':free,'protected_floor_bytes':floor,'headroom_bytes':free-floor,'memory':mem,'scope':'OS metadata and explicitly allowed operational panel fields only; no live account, positions, price or database contents read','expansion_disk_growth_and_runway':'unmeasured; pilot/full load required before launch'};out=ROOT/'receipts/LEGACY_BASELINE.json';fd=os.open(out,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
 with os.fdopen(fd,'w') as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
