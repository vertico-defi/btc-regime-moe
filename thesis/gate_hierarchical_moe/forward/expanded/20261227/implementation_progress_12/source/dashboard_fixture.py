"""Read-only synthetic/pilot account viewer. Not the production dashboard."""
import argparse,json,sqlite3,sys,time,zlib
from decimal import Decimal
from pathlib import Path
from urllib.parse import quote
sys.path.insert(0,str(Path(__file__).resolve().parent))
from account import Account
ROOT=Path(__file__).resolve().parents[1]

def open_database(folder):
 folder=Path(folder).absolute();allowed=(ROOT/'tmp/synthetic',ROOT/'pilot')
 if folder.resolve()!=folder or not any(base in folder.parents for base in allowed):raise ValueError('viewer restricted to synthetic and pilot journals')
 path=folder/'paper.sqlite3'
 if path.is_symlink() or not path.is_file():raise ValueError('missing or unsafe journal')
 return sqlite3.connect('file:'+quote(str(path),safe='/')+'?mode=ro',uri=True,timeout=2)

def sample(db,filter_text=''):
 db.execute('BEGIN')
 try:
  signature=db.execute("SELECT v FROM meta WHERE k='signature'").fetchone()
  if signature is None:raise ValueError('missing journal scope')
  scope=json.loads(signature[0])['scope']
  if scope not in ('synthetic','pilot'):raise ValueError('unsupported journal scope')
  raw=db.execute("SELECT v FROM meta WHERE k='checkpoint'").fetchone()
  tick=db.execute('SELECT t,bid,ask,receive_ms FROM ticks ORDER BY t DESC LIMIT 1').fetchone()
  if raw is None or tick is None:return {'scope':'PRELIMINARY VIEWER','status':'NO CHECKPOINT'}
  state=json.loads(zlib.decompress(raw[0]))
  if tick[0]!=state['timestamp_ms']:raise ValueError('checkpoint clock mismatch')
  mid=None if tick[1] is None or tick[2] is None else str((Decimal(tick[1])+Decimal(tick[2]))/2)
  rows=[]
  for key,raw_account in sorted(state['accounts'].items()):
   if filter_text.lower() not in key.lower():continue
   a=Account.from_dict(raw_account);view=a.snapshot(mid);rows.append({'key':key,'position':view['position'],'equity':view['equity'],'pending':view['pending'],'trades':view['trades'],'halted':view['halted']})
  age=None if tick[3] is None else time.time_ns()//1000000-tick[3]
  return {'scope':'PRELIMINARY '+scope.upper()+' VIEWER','timestamp_ms':tick[0],'quote_age_ms':age,'quote_fresh':age is not None and 0<=age<=2000,'accounts':len(state['accounts']),'matched':len(rows),'decisions':state['decisions'],'missed':state['missed'],'faulted':state['faulted'],'rows':rows}
 finally:db.rollback()

def main():
 p=argparse.ArgumentParser();p.add_argument('folder');p.add_argument('--filter',default='');p.add_argument('--follow',action='store_true');a=p.parse_args();db=open_database(a.folder)
 try:
  while True:
   print(json.dumps(sample(db,a.filter),sort_keys=True,allow_nan=False),flush=True)
   if not a.follow:break
   time.sleep(2)
 except KeyboardInterrupt:pass
 finally:db.close()

if __name__=='__main__':main()
