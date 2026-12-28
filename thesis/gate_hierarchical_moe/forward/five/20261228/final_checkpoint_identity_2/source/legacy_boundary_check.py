"""Read-only aggregate legacy checkpoint check; never authorizes or stops it."""
import json,sqlite3,time
from pathlib import Path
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
def main():
 if DB.is_symlink() or DB.resolve()!=DB:raise ValueError('unsafe legacy journal path')
 db=sqlite3.connect(DB.as_uri()+'?mode=ro',uri=True,timeout=.25)
 try:
  db.execute('PRAGMA query_only=ON');db.execute('BEGIN');meta=dict(db.execute("SELECT k,v FROM meta WHERE k IN ('signature','checkpoint')"));row=db.execute('SELECT t FROM grid ORDER BY t DESC LIMIT 1').fetchone()
  if row is None:raise ValueError('legacy grid unavailable')
  result=assess(json.loads(meta['signature']),json.loads(meta['checkpoint']),row[0],time.time_ns()//1000000)
 finally:db.close()
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
