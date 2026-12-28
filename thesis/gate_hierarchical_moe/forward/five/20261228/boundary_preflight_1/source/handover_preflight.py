"""Read-only transition blockers; never stops, starts or changes a service."""
import json,os,sqlite3,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];EX=ROOT.parent;sys.path.insert(0,str(ROOT/'src'));sys.path.append(str(EX/'gate_moe_forward_expanded/src'))
import guard4b
import standby_readiness
import service_identity
import standby_journal_attestation
import legacy_boundary_check
def service(unit):
 p=subprocess.run(['systemctl','--user','show',unit,'-p','LoadState','-p','ActiveState','-p','MainPID','-p','UnitFileState'],capture_output=True,text=True,timeout=3)
 if p.returncode:raise RuntimeError('user service metadata unavailable')
 return dict(x.split('=',1) for x in p.stdout.splitlines() if '=' in x)
def standby_ok(state,panel,identity,now_ms):
 pid=state.get('worker_pid');last=panel.get('last_slot_ms')
 return (state.get('status')=='data_only_standby_running' and type(pid) is int and identity is not None and identity.get('pid')==pid and identity.get('ticks')==state.get('worker_start_ticks') and identity.get('state') not in ('Z','X','T','t') and panel.get('scope')=='DATA-ONLY STANDBY' and panel.get('writer_pid')==pid and panel.get('running') is True and panel.get('ready') is True and type(panel.get('accounts')) is int and panel['accounts']==0 and type(last) is int and 0<=now_ms-last<=3000)
def main():
 old=service('gate-moe-paper.service');publisher=service('solana-research-publisher.service');writer=False;observation=None;identity_error=None;boundary=None
 try:
  observation=service_identity.observe_original(ROOT.parent.parent)
  writer=observation['pid']==int(old.get('MainPID','0'))
 except (OSError,ValueError,TypeError,RuntimeError,subprocess.SubprocessError) as exc:identity_error=type(exc).__name__+': '+str(exc)
 if writer:
  try:boundary=legacy_boundary_check.inspect()
  except (OSError,ValueError,TypeError,RuntimeError,sqlite3.Error,subprocess.SubprocessError):pass
 state_path=ROOT/'pilot/supervisor.json';state=json.loads(state_path.read_text()) if state_path.is_file() else {};pilot=standby_readiness.inspect()['checks']['pilot_independent_recovery']
 standby=False;ss={};journal_observation=None
 try:
  ss=json.loads((ROOT/'production/standby_supervisor.json').read_text());folder=Path(ss['folder']).absolute()
  if folder.parent!=ROOT/'production' or folder.resolve()!=folder or folder.is_symlink():raise ValueError('unsafe standby folder')
  panel=json.loads((folder/'panel.json').read_text());journal_observation=standby_journal_attestation.inspect(ss,panel);standby=standby_ok(ss,panel,guard4b.identity(ss.get('worker_pid')),time.time_ns()//1000000) and journal_observation.get('status')=='standby_empty_journal_and_lock_verified_only'
 except (OSError,ValueError,TypeError,KeyError,RuntimeError,sqlite3.Error):pass
 evidence=ROOT.parent.parent/'thesis_evidence/gate_forward_original18/20261227T174822.500000Z/INTERIM_V2_VERIFICATION.json';report=json.loads(evidence.read_text()) if evidence.is_file() else {};interim=report.get('status')=='pass_interim_v2_with_disclosed_drawdown_limit'
 blockers=[]
 if old.get('ActiveState')!='active' or not writer:blockers.append('original paper writer identity or active status not confirmed')
 if not isinstance(boundary,dict) or boundary.get('flat_no_pending') is not True:blockers.append('fresh flat original checkpoint with no pending actions not confirmed')
 if publisher.get('ActiveState')=='active':blockers.append('active Solana research publisher depends on fresh original-journal checkpoints')
 else:blockers.append('legacy publisher is not confirmed active')
 if not interim:blockers.append('interim thesis package retains unresolved scientific verification limitations')
 if not pilot:blockers.append('isolated five-policy public pilot and independent acceptance are incomplete')
 if not standby:blockers.append('data-only standby is not independently confirmed ready')
 blockers.append('reversible rollback verification and a safe retirement boundary have not been established')
 print(json.dumps({'status':'handover_blocked' if blockers else 'handover_preflight_only','legacy_service':old,'legacy_writer_identity_confirmed':writer,'legacy_identity_observation':observation,'legacy_identity_error':identity_error,'legacy_checkpoint_aggregate':boundary,'dependent_publisher':publisher,'pilot_status':state.get('status'),'pilot_independent_recovery':pilot,'standby_status':ss.get('status'),'standby_ready':standby,'standby_journal_attestation':journal_observation,'interim_status':report.get('status'),'blockers':blockers},indent=2))
if __name__=='__main__':main()
