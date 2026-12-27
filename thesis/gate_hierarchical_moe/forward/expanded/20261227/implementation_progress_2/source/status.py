"""Read-only status for an expansion that is not yet enrolled."""
import argparse,hashlib,json,subprocess,time
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];LIVE=ROOT.parent/'gate_moe_forward'

def main():
 p=argparse.ArgumentParser();p.add_argument('command',choices=('status','inventory','verify'));p.add_argument('--read-only',action='store_true');a=p.parse_args()
 if a.command=='verify' and not a.read_only:p.error('verification currently requires --read-only')
 inventory=json.loads((ROOT/'MODEL_INVENTORY.json').read_text());source=json.loads((ROOT/'SOURCE_INVENTORY.json').read_text())
 if a.command=='inventory':
  print(json.dumps({'status':'not_reconciled','expected_by_phase':inventory['expected_counts'],'expected_labels':inventory['total_expected'],'deployment_ready':0,'unresolved':len(inventory['labels']),'reason':'lineage, aliases, policy adapters, full parity, load test and live pilot are incomplete'},indent=2));return
 if a.command=='verify':
  expected='b363bc9a98dfc789e6363192f6bbb02c0efc2d65601f743dc8e4af8a2f763c9a';actual=hashlib.sha256((ROOT/'PROTOCOL.md').read_bytes()).hexdigest()
  if actual!=expected or source['protocol_sha256']!=actual:raise ValueError('protocol identity mismatch')
  receipts={}
  for p in (ROOT/'receipts').glob('PARTIAL*.json'):
   v=json.loads(p.read_text());name={'PARTIAL_6A_HMM_PARITY.json':'regime.py','PARTIAL_6A_DIRECTIONAL_PARITY.json':'regime.py','PARTIAL_FEATURE_PARITY.json':'features.py','PARTIAL_CONNECTED_PARITY.json':'thin_path.py','PARTIAL_INTEGRATED81_PARITY.json':'thin_path.py','PARTIAL_INTEGRATED213_PARITY.json':'thin_path.py','PARTIAL_ECONOMIC_PARITY.json':'economic.py'}.get(p.name);digest=hashlib.sha256((ROOT/'src'/name).read_bytes()).hexdigest() if name else None
   receipts[p.name]={'status':v.get('status'),'adapter_current':None if not name else v.get('adapter_sha256')==digest}
  print(json.dumps({'status':'partial_verification_only','protocol_sha256':actual,'receipts':receipts,'production_ready':False},indent=2));return
 proc=subprocess.run(['systemctl','--user','show','gate-moe-paper.service','-p','ActiveState','-p','MainPID'],text=True,capture_output=True,timeout=5);legacy=dict(line.split('=',1) for line in proc.stdout.splitlines() if '=' in line) if proc.returncode==0 else {'status':'unknown: user service manager unavailable'}
 panel=LIVE/'paper_state/panel.json';info=json.loads(panel.read_text());allowed=('status','received','missed','reconnects','rejected','streak','decision_ms');limited={k:info.get(k) for k in allowed};limited['panel_age_seconds']=round(time.time()-panel.stat().st_mtime,3)
 print(json.dumps({'expansion':'not_running','reason':'required pre-enrollment verification incomplete','legacy_service':legacy,'legacy_operational_fields':limited,'inventory_expected':inventory['total_expected'],'verified_active_expansion_accounts':0},indent=2))
if __name__=='__main__':main()
