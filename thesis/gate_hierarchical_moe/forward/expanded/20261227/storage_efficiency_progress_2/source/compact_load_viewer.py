"""Synthetic-only read-only metadata viewer for compact load testing."""
import json,sqlite3,sys,time
from pathlib import Path
from urllib.parse import quote
ROOT=Path(__file__).resolve().parents[1]
def main():
 if len(sys.argv)!=2:raise ValueError('synthetic fixture required')
 folder=Path(sys.argv[1]).absolute();base=ROOT/'tmp/synthetic';path=folder/'compact.sqlite3'
 if base not in folder.parents or folder.resolve()!=folder or path.is_symlink():raise ValueError('unsafe viewer scope')
 db=sqlite3.connect('file:'+quote(str(path),safe='/')+'?mode=ro',uri=True,timeout=2)
 try:
  signature=json.loads(db.execute("SELECT v FROM meta WHERE k='signature'").fetchone()[0])
  if signature['scope']!='synthetic_compact_fixture_v1':raise ValueError('not a synthetic compact fixture')
  while True:
   cursor=json.loads(db.execute("SELECT v FROM meta WHERE k='cursor'").fetchone()[0]);decisions=db.execute('SELECT count(*) FROM decisions').fetchone()[0];print(json.dumps({'scope':'SYNTHETIC COMPACT METADATA VIEWER','cursor_ms':cursor,'decisions':decisions}),flush=True);time.sleep(2)
 finally:db.close()
if __name__=='__main__':main()
