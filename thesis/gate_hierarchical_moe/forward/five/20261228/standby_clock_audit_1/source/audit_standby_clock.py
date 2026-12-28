"""Read-only aggregate check of the data-only standby's committed warm clock."""
import hashlib,json,os,sqlite3,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;EX=ROOT.parent
sys.path.insert(0,str(HERE));sys.path.append(str(EX/'gate_moe_forward_expanded/src'))
import guard4b
from clock_guard import ClockProbe
from handover_preflight import standby_ok
WARM=18001

def inspect_clock(db):
 end=db.execute('SELECT max(t) FROM ticks WHERE t%60000=0').fetchone()[0]
 if type(end) is not int:raise ValueError('no committed minute endpoint')
 row=db.execute('''SELECT count(*),min(t),max(t),
  sum(CASE WHEN t%100!=0 OR typeof(exchange_ms)!='integer' OR typeof(receive_ms)!='integer' OR book_id IS NULL
   OR bid IS NULL OR bid_size IS NULL OR ask IS NULL OR ask_size IS NULL
   OR exchange_ms>receive_ms OR receive_ms>t OR t-exchange_ms>2000
   OR CAST(bid AS REAL)<=0 OR CAST(bid_size AS REAL)<=0 OR CAST(ask AS REAL)<=CAST(bid AS REAL)
   OR CAST(ask_size AS REAL)<=0 OR CAST(bid AS REAL)>=1.0e308 OR CAST(bid_size AS REAL)>=1.0e308
   OR CAST(ask AS REAL)>=1.0e308 OR CAST(ask_size AS REAL)>=1.0e308 THEN 1 ELSE 0 END),
  sum(CASE WHEN t%60000=0 THEN 1 ELSE 0 END)
  FROM ticks WHERE t BETWEEN ? AND ?''',(end-1800000,end)).fetchone()
 count,first,last,bad,minutes=row
 if (count,first,last,bad,minutes)!=(WARM,end-1800000,end,0,31):raise ValueError('standby committed clock has gaps or invalid observations')
 return {'committed_minute_ms':end,'clock_slots':count,'invalid_slots':bad,'minute_boundaries':minutes}

def main():
 py=EX/'macrohft_benchmark/.venv311/bin/python'
 if Path(sys.executable).resolve()!=py.resolve() or not sys.flags.isolated or not sys.flags.dont_write_bytecode:raise ValueError('verified isolated interpreter required')
 os.umask(0o077);state=json.loads((ROOT/'production/standby_supervisor.json').read_text());folder=Path(state['folder']).absolute()
 if folder.parent!=ROOT/'production' or folder.resolve()!=folder or folder.is_symlink():raise ValueError('unsafe standby folder')
 panel_path=folder/'panel.json';dbpath=folder/'paper.sqlite3'
 if panel_path.is_symlink() or dbpath.is_symlink():raise ValueError('unsafe standby artifact')
 probe=ClockProbe(ROOT,EX);sample=probe.read()
 if sample['alerts'] or sample['warnings']:raise ValueError('resource guard is not healthy')
 def check_panel():
  panel=json.loads(panel_path.read_text());ident=guard4b.identity(state.get('worker_pid'))
  if not standby_ok(state,panel,ident,time.time_ns()//1000000):raise ValueError('standby identity or readiness is not current')
  return panel
 before=check_panel();db=sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True,timeout=5)
 try:
  db.execute('PRAGMA query_only=ON');db.execute('BEGIN');result=inspect_clock(db)
 finally:db.close()
 after=check_panel();latest=json.loads((ROOT/'production/standby_supervisor.json').read_text());sample=probe.read()
 if sample['alerts'] or sample['warnings'] or latest.get('worker_pid')!=state['worker_pid'] or latest.get('worker_start_ticks')!=state['worker_start_ticks'] or after['last_slot_ms']<before['last_slot_ms'] or not 0<=after['last_slot_ms']-result['committed_minute_ms']<63000:raise ValueError('standby or guard changed during audit')
 out={'status':'pass_committed_data_only_standby_clock_only','worker_pid':state['worker_pid'],'worker_start_ticks':state['worker_start_ticks'],**result,'source_sha256':{n:hashlib.sha256((HERE/n).read_bytes()).hexdigest() for n in ('audit_standby_clock.py','handover_preflight.py','service_identity.py')},'limitations':['Read-only aggregate clock check; not independent model inference or production authorization.','A future interruption can invalidate readiness; recheck immediately before a transition.']}
 dest=ROOT/('STANDBY_CLOCK_AUDIT_'+str(time.time_ns())+'.json');fd=os.open(dest,os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,'w') as stream:json.dump(out,stream,sort_keys=True,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
 print(json.dumps({'receipt':str(dest),'receipt_sha256':hashlib.sha256(dest.read_bytes()).hexdigest(),**out}),flush=True)

if __name__=='__main__':main()
