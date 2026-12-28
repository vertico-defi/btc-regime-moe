"""Read-only aggregate legacy checkpoint check; never authorizes or stops it."""
import json,os,sqlite3,stat,time
from pathlib import Path
import service_identity
ROOT=Path(__file__).resolve().parents[1];DB=ROOT.parent/'gate_moe_forward/paper_state/paper.sqlite3';ARMS={'F','A','N','S','Nj','Aj'};SEEDS={42,43,44}
def assess(signature,checkpoint,grid_t,now_ms):
 arms=signature.get('arms');seeds=signature.get('seeds');fees=signature.get('fees')
 if type(signature.get('schema')) is not int or signature['schema']!=1 or signature.get('mode')!='PAPER' or type(fees) not in (int,float) or fees!=0 or not isinstance(arms,list) or len(arms)!=len(ARMS) or set(arms)!=ARMS or not isinstance(seeds,list) or len(seeds)!=len(SEEDS) or any(type(x) is not int for x in seeds) or set(seeds)!=SEEDS:raise ValueError('legacy signature mismatch')
 expected={f'{a}.{s}' for a in ARMS for s in SEEDS};accounts=checkpoint.get('accounts',{})
 if not isinstance(accounts,dict) or set(accounts)!=expected:raise ValueError('legacy roster mismatch')
 t=checkpoint.get('t')
 if type(t) is not int or t%100 or t!=grid_t or type(now_ms) is not int:raise ValueError('checkpoint clock mismatch')
 exposure=pending=halted=stale_accounts=0
 for a in accounts.values():
  if not isinstance(a,dict) or type(a.get('position')) is not int or a['position'] not in (-1,0,1) or type(a.get('pending_side')) is not int or a['pending_side'] not in (-1,0,1) or type(a.get('halted')) is not bool:raise ValueError('invalid account state')
  exposure+=a['position']!=0;pending+=a['pending_side']!=0 or a.get('pending_reason') is not None;halted+=a['halted'];stale_accounts+=not a['halted'] and a.get('last_ms')!=t
 age=now_ms-t;fresh=0<=age<=5000
 return {'status':'aggregate_checkpoint_check_only','accounts':len(accounts),'exposed_accounts':exposure,'pending_accounts':pending,'halted_accounts':halted,'stale_accounts':stale_accounts,'checkpoint_ms':t,'observed_at_ms':now_ms,'checkpoint_age_ms':age,'fresh':fresh,'flat_no_pending':fresh and not(exposure or pending or halted or stale_accounts),'limitations':['A flat snapshot is not a safe retirement boundary: decisions can race shutdown.','Publisher dependency, service identity, rollback, standby and pilot are separately required.']}
def _inspect(path,observe,clock):
 path=Path(path).absolute()
 if path.is_symlink() or path.resolve()!=path:raise ValueError('unsafe legacy journal path')
 before=observe()
 if before.get('status')!='active_writer_identity_and_lock_verified_only':raise ValueError('legacy writer identity not confirmed')
 st=path.stat(follow_symlinks=False)
 if not stat.S_ISREG(st.st_mode) or st.st_uid!=os.getuid() or st.st_nlink!=1:raise ValueError('unsafe legacy journal identity')
 db=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True,timeout=.25)
 try:
  db.execute('PRAGMA query_only=ON');db.execute('BEGIN');meta=dict(db.execute("SELECT k,v FROM meta WHERE k IN ('signature','checkpoint')"));row=db.execute('SELECT t FROM grid ORDER BY t DESC LIMIT 1').fetchone()
  if row is None or set(meta)!={'signature','checkpoint'}:raise ValueError('legacy grid or checkpoint unavailable')
  result=assess(json.loads(meta['signature']),json.loads(meta['checkpoint']),row[0],clock())
  after=observe();end=path.stat(follow_symlinks=False)
  if before!=after or (st.st_dev,st.st_ino,st.st_nlink)!=(end.st_dev,end.st_ino,end.st_nlink):raise ValueError('legacy writer or journal identity changed')
 finally:db.close()
 return result
def inspect():
 project=ROOT.parent.parent
 if project!=Path.home()/'TradingUni':raise ValueError('unexpected legacy workspace')
 return _inspect(DB,lambda:service_identity.observe_original(project),lambda:time.time_ns()//1000000)
def main():
 result=inspect()
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
