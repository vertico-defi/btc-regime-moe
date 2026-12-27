"""Read one synthetic/pilot decision without touching the original service."""
import argparse,json,sys,zlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dashboard_fixture import open_database

def inspect(folder,policy,timestamp=None):
 db=open_database(folder)
 try:
  db.execute('BEGIN')
  row=(db.execute('SELECT t,payload FROM decisions ORDER BY t DESC LIMIT 1').fetchone() if timestamp is None else db.execute('SELECT t,payload FROM decisions WHERE t=?',(timestamp,)).fetchone())
  if row is None:raise ValueError('decision not found')
  t,raw=row;decision=json.loads(zlib.decompress(raw));prediction=decision['predictions'].get(policy)
  if prediction is None:raise ValueError('policy not found in decision')
  book=db.execute('SELECT exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size FROM ticks WHERE t=?',(t,)).fetchone()
  next_book=db.execute('SELECT exchange_ms,receive_ms,book_id,bid,bid_size,ask,ask_size FROM ticks WHERE t=?',(t+100,)).fetchone()
  events=[json.loads(zlib.decompress(x[0])) for x in db.execute('SELECT payload FROM events WHERE account=? AND t IN (?,?) ORDER BY t,ordinal',(policy,t,t+100))]
  return {'scope':'PRELIMINARY SYNTHETIC/PILOT INSPECTION','timestamp_ms':t,'policy':policy,'quote':book,'next_slot_quote':next_book,'features':decision['features'],'state':decision['state'],'state_reset':decision['state_reset'],'prediction':prediction,'prepared_entry_intent':decision['prepared_entry_intents'].get(policy),'on_time':decision['on_time'],'risk_allowed':decision['risk_allowed'],'events':events}
 finally:db.close()

def main():
 p=argparse.ArgumentParser();p.add_argument('folder');p.add_argument('policy');p.add_argument('--timestamp-ms',type=int);a=p.parse_args();print(json.dumps(inspect(a.folder,a.policy,a.timestamp_ms),sort_keys=True,allow_nan=False))
if __name__=='__main__':main()
