"""Read-only progress and post-restart recovery status for the rehearsal."""
import argparse,sqlite3,json,datetime
from pathlib import Path

def iso(t):return datetime.datetime.fromtimestamp(t/1e9,datetime.timezone.utc).isoformat() if t else None

def main():
 p=argparse.ArgumentParser();p.add_argument('--db',default='runs/rehearsal/feed.sqlite3');a=p.parse_args();db=sqlite3.connect(Path(a.db).resolve().as_uri()+'?mode=ro',uri=True);db.execute('pragma query_only=ON')
 restart=db.execute("select max(received_ns) from events where venue='system' and kind='restart'").fetchone()[0];latest=db.execute('select decision_ns,status,details from decisions order by decision_ns desc limit 1').fetchone();counts=dict(db.execute('select status,count(*) from decisions group by status'));pred=db.execute('select count(*) from predictions where confirmed_ns is not null').fetchone()[0];matched=db.execute('select count(*) from predictions p join outcomes o using(decision_ns) where p.confirmed_ns is not null').fetchone()[0];unobs=db.execute('select count(*) from unobservable').fetchone()[0];pending=db.execute('select count(*) from predictions p left join outcomes o using(decision_ns) left join unobservable u using(decision_ns) where p.confirmed_ns is not null and o.decision_ns is null and u.decision_ns is null').fetchone()[0];warm=db.execute("select count(*) from decisions where decision_ns>? and status='warmup'",(restart,)).fetchone()[0];post=db.execute('select min(p.decision_ns) from predictions p join outcomes o using(decision_ns) where p.decision_ns>? and p.confirmed_ns is not null',(restart,)).fetchone()[0];reasons=db.execute("select details,count(*) from decisions where status='skipped' group by details").fetchall()
 print(json.dumps({'restart_utc':iso(restart),'latest_decision_utc':iso(latest[0]) if latest else None,'latest_status':latest[1] if latest else None,'decisions':counts,'confirmed_forecasts':pred,'matched_outcomes':matched,'pending':pending,'unobservable':unobs,'warmup_bars_since_restart_total':warm,'first_matched_after_restart_utc':iso(post),'skip_reasons':reasons},indent=2))
if __name__=='__main__':main()
