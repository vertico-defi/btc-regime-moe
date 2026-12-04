"""Durable, idempotent forecast/outcome ledger. Does not itself consume a feed."""
import json,sqlite3,time
from pathlib import Path

class Ledger:
 def __init__(self,path):
  p=Path(path);p.parent.mkdir(parents=True,exist_ok=True);self.db=sqlite3.connect(p);self.db.execute('pragma journal_mode=WAL');self.db.execute('pragma synchronous=FULL');self.db.execute('create table if not exists forecasts(decision_ns integer primary key,committed_ns integer not null,payload text not null)');self.db.execute('create table if not exists outcomes(decision_ns integer primary key,observed_ns integer not null,payload text not null,foreign key(decision_ns) references forecasts(decision_ns))');self.db.commit()
 def forecast(self,decision_ns,payload,now_ns=None):
  now_ns=time.time_ns() if now_ns is None else now_ns
  if now_ns<decision_ns or now_ns>=decision_ns+60_000_000_000:raise ValueError('prediction must be committed after decision and before horizon')
  text=json.dumps(payload,sort_keys=True,separators=(',',':'))
  with self.db:
   old=self.db.execute('select payload from forecasts where decision_ns=?',(decision_ns,)).fetchone()
   if old:
    if old[0]!=text:raise ValueError('conflicting duplicate forecast')
    return False
   self.db.execute('insert into forecasts values (?,?,?)',(decision_ns,now_ns,text))
  return True
 def outcome(self,decision_ns,payload,observed_ns=None):
  observed_ns=time.time_ns() if observed_ns is None else observed_ns
  if observed_ns<decision_ns+60_000_000_000:raise ValueError('outcome cannot be known before horizon')
  text=json.dumps(payload,sort_keys=True,separators=(',',':'))
  with self.db:
   old=self.db.execute('select payload from outcomes where decision_ns=?',(decision_ns,)).fetchone()
   if old:
    if old[0]!=text:raise ValueError('conflicting duplicate outcome')
    return False
   if not self.db.execute('select 1 from forecasts where decision_ns=?',(decision_ns,)).fetchone():raise ValueError('missing forecast')
   self.db.execute('insert into outcomes values (?,?,?)',(decision_ns,observed_ns,text))
  return True
 def close(self):self.db.close()
