"""Preliminary read-only synthetic/pilot performance, not final reporting."""
import json,math,statistics,sys,zlib
from decimal import Decimal
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from account import Account
from dashboard_fixture import open_database
DAY=86400000;SLOTS=864000

def report(folder):
 db=open_database(folder)
 try:
  db.execute('BEGIN');raw=db.execute("SELECT v FROM meta WHERE k='checkpoint'").fetchone()
  if raw is None:raise ValueError('no checkpoint')
  state=json.loads(zlib.decompress(raw[0]));last=db.execute('SELECT t,bid,ask FROM ticks ORDER BY t DESC LIMIT 1').fetchone()
  if last is None or last[0]!=state['timestamp_ms']:raise ValueError('checkpoint clock mismatch')
  mid=None if last[1] is None or last[2] is None else str((Decimal(last[1])+Decimal(last[2]))/2)
  days={int(day):(count,valid) for day,count,valid in db.execute('SELECT CAST(t/86400000 AS INTEGER),count(*),sum(CASE WHEN bid IS NOT NULL THEN 1 ELSE 0 END) FROM ticks GROUP BY CAST(t/86400000 AS INTEGER)')}
  marks={}
  for t,key,equity,turnover,valid in db.execute('SELECT t,account,equity,turnover,quote_valid FROM daily_marks ORDER BY t,account'):marks.setdefault(key,[]).append((t,equity,turnover,valid))
  rows=[]
  for key,raw_account in sorted(state['accounts'].items()):
   account=Account.from_dict(raw_account);view=account.snapshot(mid);daily=[];incomplete=0;account_marks=marks.get(key,[])
   for first,second in zip(account_marks,account_marks[1:]):
    t,a,_,qa=first;u,b,_,qb=second;count,valid=days.get(t//DAY,(0,0))
    if u!=t+DAY or not qa or not qb or a is None or b is None or a<=0 or count!=SLOTS or valid!=SLOTS:incomplete+=1;continue
    daily.append(b/a-1)
   sd=statistics.stdev(daily) if len(daily)>=2 else None;sharpe=statistics.mean(daily)/sd*math.sqrt(365) if sd is not None and sd>0 else None
   rows.append({'key':key,'gross_return':view['gross_return'],'sharpe':sharpe,'max_drawdown':view['max_drawdown'],'turnover':view['turnover'],'complete_days':len(daily),'incomplete_mark_intervals':incomplete,'fewer_than_30_returns':len(daily)<30})
  return {'status':'PRELIMINARY SYNTHETIC/PILOT PERFORMANCE','timestamp_ms':last[0],'accounts':rows,'limitations':['Exposure and full matched-date pair summaries are not yet implemented.','No aliases are deduplicated.']}
 finally:db.close()

if __name__=='__main__':
 if len(sys.argv)!=2:raise SystemExit('usage: performance_fixture.py SYNTHETIC_OR_PILOT_DIRECTORY')
 print(json.dumps(report(Path(sys.argv[1])),sort_keys=True,allow_nan=False))
